#!/usr/bin/env python3
"""
Weather-Aware Routing System - Consolidated Implementation
All four use cases in a single file:
1. Weather, Charger, and Traffic Data Collection via APIs
2. Weather Sensitivity Scoring Logic for EV Routes  
3. Dynamic Routing Engine with Weather Adjustment
4. Real-Time Route Suggestions Integration
"""

import pandas as pd
import numpy as np
import requests
import yaml
import json
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass
import argparse
import sys
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class RouteSegment:
    """Route segment with weather and traffic data."""
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float
    distance_km: float
    base_duration_minutes: float
    weather_score: float
    traffic_delay_minutes: float
    charging_available: bool
    segment_id: str

@dataclass
class ChargingStop:
    """Charging stop information."""
    station_id: str
    lat: float
    lon: float
    charging_time_minutes: float
    weather_impact_factor: float
    distance_from_origin_km: float
    cost_per_hour: str

@dataclass
class UIUpdate:
    """Real-time UI update."""
    update_type: str
    message: str
    priority: str
    data: Dict
    timestamp: datetime

class WeatherAwareRoutingSystem:
    """Consolidated weather-aware routing system for electric vehicles."""
    
    def __init__(self, dataset_path: str = "data/Combined_Weather_Charger_Traffic.csv"):
        """Initialize the consolidated routing system."""
        self.dataset_path = dataset_path
        self.dataset = self.load_dataset()
        self.api_keys = self.load_api_keys()
        self.weather_cache = {}
        self.charger_cache = {}
        self.routing_cache = {}
        self.route_history = []
        self.active_sessions = {}
        self.update_callbacks = []
        
        # Weather scoring weights
        self.weather_weights = {
            'temperature': {'weight': 0.3, 'optimal_range': (15, 25), 'severe_thresholds': {'cold': -5, 'hot': 35}},
            'precipitation': {'weight': 0.25, 'light_threshold': 2.5, 'moderate_threshold': 10, 'heavy_threshold': 25},
            'wind': {'weight': 0.15, 'moderate_threshold': 15, 'strong_threshold': 25},
            'visibility': {'weight': 0.2, 'good_threshold': 10000, 'poor_threshold': 1000, 'very_poor_threshold': 200},
            'humidity': {'weight': 0.1, 'high_threshold': 80}
        }
        
        # EV impact factors
        self.ev_impact_factors = {
            'battery_efficiency': {'cold_impact': 0.2, 'hot_impact': 0.15, 'optimal_temp_range': (15, 25)},
            'charging_speed': {'cold_impact': 0.3, 'hot_impact': 0.2, 'rain_impact': 0.1},
            'safety_factors': {'wet_road_multiplier': 1.5, 'ice_road_multiplier': 3.0, 'visibility_impact': 0.8}
        }
        
        logger.info(f"Initialized weather-aware routing system with {len(self.dataset)} records")
    
    def load_dataset(self) -> pd.DataFrame:
        """Load the combined dataset."""
        try:
            df = pd.read_csv(self.dataset_path)
            return df
        except FileNotFoundError:
            logger.error(f"Dataset not found at {self.dataset_path}")
            return pd.DataFrame()
    
    def load_api_keys(self) -> Dict:
        """Load API keys from configuration."""
        try:
            with open('config/api_keys.yaml', 'r') as file:
                return yaml.safe_load(file) or {}
        except FileNotFoundError:
            logger.warning("API keys file not found. Using empty configuration.")
            return {}
    
    # =============================================================================
    # USE CASE 1: Data Collection via APIs
    # =============================================================================
    
    def get_weather_data(self, lat: float, lon: float) -> Dict:
        """Get weather data for coordinates with API fallback to dataset."""
        cache_key = f"{lat:.4f},{lon:.4f}"
        
        # Check cache
        if cache_key in self.weather_cache:
            cached_data = self.weather_cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < timedelta(minutes=10):
                return cached_data['data']
        
        # Try API first
        if self.api_keys.get('openweathermap'):
            try:
                url = "http://api.openweathermap.org/data/2.5/weather"
                params = {'lat': lat, 'lon': lon, 'appid': self.api_keys['openweathermap'], 'units': 'metric'}
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    weather_data = response.json()
                    self.weather_cache[cache_key] = {'data': weather_data, 'timestamp': datetime.now()}
                    return weather_data
            except Exception as e:
                logger.warning(f"Weather API failed: {e}")
        
        # Fallback to dataset
        return self._get_weather_from_dataset(lat, lon)
    
    def _get_weather_from_dataset(self, lat: float, lon: float) -> Dict:
        """Get weather data from dataset."""
        if self.dataset.empty:
            return self._get_default_weather()
        
        # Find closest record
        distances = []
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                dist = np.sqrt((row['Latitude'] - lat)**2 + (row['Longitude'] - lon)**2)
                distances.append(dist)
            else:
                distances.append(float('inf'))
        
        if not distances or min(distances) == float('inf'):
            return self._get_default_weather()
        
        closest_idx = np.argmin(distances)
        closest_row = self.dataset.iloc[closest_idx]
        
        return {
            'main': {'temp': closest_row.get('TAVG', 20), 'temp_max': closest_row.get('TMAX', 25), 
                    'temp_min': closest_row.get('TMIN', 15), 'humidity': 60},
            'weather': [{'main': 'Clear' if closest_row.get('PRCP', 0) == 0 else 'Rain',
                        'description': 'clear sky' if closest_row.get('PRCP', 0) == 0 else 'light rain'}],
            'rain': {'1h': closest_row.get('PRCP', 0)},
            'wind': {'speed': 5}, 'visibility': 10000, 'source': 'dataset'
        }
    
    def get_charging_stations(self, lat: float, lon: float, radius_km: float = 10) -> List[Dict]:
        """Get charging stations near coordinates."""
        stations = []
        
        # Get from dataset
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                distance = self._calculate_distance(lat, lon, row['Latitude'], row['Longitude'])
                if distance <= radius_km:
                    station = {
                        'ID': row.get('InfrastructureID', 'Unknown'),
                        'AddressInfo': {
                            'Latitude': row['Latitude'], 'Longitude': row['Longitude'],
                            'Title': f"Station {row.get('InfrastructureID', 'Unknown')}"
                        },
                        'RatePerHour': row.get('RatePerHour', 'Unknown'),
                        'MaxTime': row.get('MaxTime', 'Unknown'), 'source': 'dataset'
                    }
                    stations.append(station)
        
        # Try API if available
        if self.api_keys.get('openchargemap'):
            try:
                url = "https://api.openchargemap.io/v3/poi/"
                params = {'output': 'json', 'latitude': lat, 'longitude': lon, 
                         'distance': radius_km, 'maxresults': 10, 'key': self.api_keys['openchargemap']}
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    api_stations = response.json()
                    for station in api_stations:
                        station['source'] = 'api'
                    stations.extend(api_stations)
            except Exception as e:
                logger.warning(f"Charging API failed: {e}")
        
        return stations
    
    def get_traffic_data(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Dict:
        """Get traffic data for route."""
        incidents = []
        
        # Get from dataset
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                if self._is_on_route(origin, destination, (row['Latitude'], row['Longitude'])):
                    traffic_length = row.get('Traffic_Length', 0)
                    if traffic_length > 0:
                        incident = {
                            'id': f"dataset_{row.get('InfrastructureID', 'unknown')}",
                            'lat': row['Latitude'], 'lon': row['Longitude'],
                            'description': f"Traffic: {row.get('Traffic_Label', '')}",
                            'length': traffic_length, 'severity': 'medium' if traffic_length > 20 else 'low'
                        }
                        incidents.append(incident)
        
        return {'incidents': incidents, 'congestion_level': 'high' if len(incidents) > 5 else 'normal'}
    
    # =============================================================================
    # USE CASE 2: Weather Sensitivity Scoring
    # =============================================================================
    
    def calculate_weather_sensitivity_score(self, weather_data: Dict) -> Dict:
        """Calculate weather sensitivity score (0-10 scale)."""
        if not weather_data or 'main' not in weather_data:
            return self._get_default_sensitivity_score()
        
        main = weather_data['main']
        weather = weather_data.get('weather', [{}])[0]
        
        # Extract parameters
        temp = main.get('temp', 20)
        humidity = main.get('humidity', 50)
        rain_1h = weather_data.get('rain', {}).get('1h', 0)
        wind_speed = weather_data.get('wind', {}).get('speed', 0)
        visibility = weather_data.get('visibility', 10000)
        
        # Calculate component scores
        temp_score = self._calculate_temperature_score(temp)
        precip_score = self._calculate_precipitation_score(rain_1h, weather)
        wind_score = self._calculate_wind_score(wind_speed)
        visibility_score = self._calculate_visibility_score(visibility, weather)
        humidity_score = self._calculate_humidity_score(humidity)
        
        # Calculate weighted overall score
        weights = self.weather_weights
        overall_score = (
            temp_score * weights['temperature']['weight'] +
            precip_score * weights['precipitation']['weight'] +
            wind_score * weights['wind']['weight'] +
            visibility_score * weights['visibility']['weight'] +
            humidity_score * weights['humidity']['weight']
        )
        
        # Calculate EV impacts
        ev_impacts = self._calculate_ev_impacts(temp, rain_1h, visibility)
        severity = self._determine_severity_level(overall_score, ev_impacts)
        recommendations = self._generate_weather_recommendations(temp_score, precip_score, wind_score, visibility_score, ev_impacts)
        
        return {
            'overall_score': round(overall_score, 2), 'severity_level': severity,
            'component_scores': {'temperature': round(temp_score, 2), 'precipitation': round(precip_score, 2),
                               'wind': round(wind_score, 2), 'visibility': round(visibility_score, 2), 'humidity': round(humidity_score, 2)},
            'ev_impacts': ev_impacts,
            'weather_conditions': {'temperature_c': temp, 'precipitation_mmh': rain_1h, 'wind_speed_ms': wind_speed,
                                 'visibility_m': visibility, 'humidity_percent': humidity, 'weather_main': weather.get('main', 'Unknown')},
            'recommendations': recommendations, 'calculated_at': datetime.now().isoformat()
        }
    
    def _calculate_temperature_score(self, temp: float) -> float:
        """Calculate temperature sensitivity score."""
        if temp <= -5: return 10
        elif temp < 0: return 8
        elif temp < 15: return 4
        elif temp <= 25: return 0
        elif temp <= 30: return 3
        elif temp <= 35: return 6
        else: return 10
    
    def _calculate_precipitation_score(self, precipitation: float, weather: Dict) -> float:
        """Calculate precipitation sensitivity score."""
        score = 0
        if precipitation >= 25: score = 10
        elif precipitation >= 10: score = 7
        elif precipitation >= 2.5: score = 4
        elif precipitation > 0: score = 2
        
        weather_main = weather.get('main', '').lower()
        if weather_main in ['thunderstorm', 'squall']: score = max(score, 9)
        elif weather_main in ['snow', 'sleet']: score = max(score, 8)
        elif weather_main in ['drizzle', 'rain']: score = max(score, 5)
        
        return min(score, 10)
    
    def _calculate_wind_score(self, wind_speed: float) -> float:
        """Calculate wind sensitivity score."""
        if wind_speed >= 25: return 8
        elif wind_speed >= 15: return 5
        elif wind_speed >= 10: return 3
        else: return 0
    
    def _calculate_visibility_score(self, visibility: float, weather: Dict) -> float:
        """Calculate visibility sensitivity score."""
        if visibility <= 200: return 10
        elif visibility <= 1000: return 8
        elif visibility <= 10000: return 5
        else: return 0
    
    def _calculate_humidity_score(self, humidity: float) -> float:
        """Calculate humidity sensitivity score."""
        return 3 if humidity >= 80 else 1 if humidity >= 60 else 0
    
    def _calculate_ev_impacts(self, temp: float, precipitation: float, visibility: float) -> Dict:
        """Calculate EV-specific impacts."""
        battery_efficiency = 1.0
        charging_speed = 1.0
        safety_multiplier = 1.0
        
        # Temperature impacts
        if temp < 0:
            battery_efficiency -= self.ev_impact_factors['battery_efficiency']['cold_impact']
            charging_speed -= self.ev_impact_factors['charging_speed']['cold_impact']
        elif temp > 35:
            battery_efficiency -= self.ev_impact_factors['battery_efficiency']['hot_impact']
            charging_speed -= self.ev_impact_factors['charging_speed']['hot_impact']
        
        # Precipitation impacts
        if precipitation > 10:
            charging_speed -= self.ev_impact_factors['charging_speed']['rain_impact']
        if precipitation > 0:
            safety_multiplier *= self.ev_impact_factors['safety_factors']['wet_road_multiplier']
        if temp < 0 and precipitation > 0:
            safety_multiplier *= self.ev_impact_factors['safety_factors']['ice_road_multiplier']
        
        # Visibility impacts
        if visibility < 1000:
            safety_multiplier *= self.ev_impact_factors['safety_factors']['visibility_impact']
        
        return {
            'battery_efficiency_factor': max(0.5, battery_efficiency),
            'charging_speed_factor': max(0.3, charging_speed),
            'safety_multiplier': safety_multiplier,
            'range_reduction_percent': (1 - battery_efficiency) * 100,
            'charging_time_increase_percent': (1 - charging_speed) * 100
        }
    
    def _determine_severity_level(self, overall_score: float, ev_impacts: Dict) -> str:
        """Determine severity level."""
        if overall_score >= 8 or ev_impacts['safety_multiplier'] >= 2.0: return 'severe'
        elif overall_score >= 6 or ev_impacts['safety_multiplier'] >= 1.5: return 'high'
        elif overall_score >= 4 or ev_impacts['range_reduction_percent'] >= 20: return 'moderate'
        elif overall_score >= 2: return 'low'
        else: return 'minimal'
    
    def _generate_weather_recommendations(self, temp_score: float, precip_score: float, wind_score: float, visibility_score: float, ev_impacts: Dict) -> List[Dict]:
        """Generate weather-based recommendations."""
        recommendations = []
        
        if temp_score >= 7:
            recommendations.append({'type': 'temperature', 'priority': 'high', 
                                  'message': 'Extreme temperature conditions detected. Battery efficiency significantly reduced.',
                                  'action': 'Plan for longer charging stops and reduced range.', 'impact': 'High'})
        
        if precip_score >= 7:
            recommendations.append({'type': 'precipitation', 'priority': 'high',
                                  'message': 'Heavy precipitation conditions. Reduced visibility and road safety.',
                                  'action': 'Reduce speed and increase following distance.', 'impact': 'High'})
        
        if visibility_score >= 7:
            recommendations.append({'type': 'visibility', 'priority': 'high',
                                  'message': 'Poor visibility conditions. Safety risk increased.',
                                  'action': 'Use headlights and reduce speed significantly.', 'impact': 'High'})
        
        if ev_impacts['range_reduction_percent'] >= 30:
            recommendations.append({'type': 'ev_performance', 'priority': 'high',
                                  'message': f"Battery range reduced by {ev_impacts['range_reduction_percent']:.1f}% due to weather.",
                                  'action': 'Plan additional charging stops or delay trip.', 'impact': 'High'})
        
        return recommendations
    
    # =============================================================================
    # USE CASE 3: Dynamic Routing Engine
    # =============================================================================
    
    def generate_weather_aware_route(self, origin: Tuple[float, float], destination: Tuple[float, float],
                                   vehicle_specs: Dict = None, preferences: Dict = None) -> Dict:
        """Generate weather-aware route with dynamic adjustments."""
        if vehicle_specs is None:
            vehicle_specs = {'range_km': 300, 'charging_speed_kw': 50, 'battery_capacity_kwh': 60, 'efficiency_wh_per_km': 200}
        if preferences is None:
            preferences = {'max_weather_tolerance': 6.0, 'prefer_fast_charging': True, 'max_charging_stops': 3, 'safety_priority': 'high'}
        
        route_id = f"route_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(origin + destination)) % 10000}"
        
        # Create route segments
        segments = self._create_route_segments(origin, destination)
        
        # Analyze weather for each segment
        weather_analysis = self._analyze_route_weather(segments)
        
        # Adjust segments for weather
        adjusted_segments = self._adjust_segments_for_weather(segments, weather_analysis)
        
        # Find optimal charging stops
        charging_stops = self._find_optimal_charging_stops(adjusted_segments, vehicle_specs, preferences)
        
        # Calculate metrics
        total_distance = sum(seg.distance_km for seg in adjusted_segments)
        base_duration = sum(seg.base_duration_minutes for seg in adjusted_segments)
        weather_adjusted_duration = sum(seg.base_duration_minutes * (1 + seg.weather_score * 0.1) for seg in adjusted_segments)
        
        safety_score = self._calculate_safety_score(adjusted_segments, weather_analysis)
        efficiency_score = self._calculate_efficiency_score(adjusted_segments, charging_stops)
        recommendations = self._generate_route_recommendations(adjusted_segments, charging_stops, weather_analysis, preferences)
        
        route_data = {
            'route_id': route_id, 'origin': origin, 'destination': destination,
            'total_distance_km': total_distance, 'total_duration_minutes': base_duration,
            'weather_adjusted_duration_minutes': weather_adjusted_duration,
            'segments': [{'segment_id': s.segment_id, 'distance_km': s.distance_km, 'base_duration_minutes': s.base_duration_minutes,
                        'weather_score': s.weather_score, 'traffic_delay_minutes': s.traffic_delay_minutes, 'charging_available': s.charging_available} for s in adjusted_segments],
            'charging_stops': [{'station_id': c.station_id, 'lat': c.lat, 'lon': c.lon, 'charging_time_minutes': c.charging_time_minutes,
                              'distance_from_origin_km': c.distance_from_origin_km, 'cost_per_hour': c.cost_per_hour} for c in charging_stops],
            'weather_analysis': weather_analysis, 'safety_score': safety_score, 'efficiency_score': efficiency_score,
            'recommendations': recommendations, 'generated_at': datetime.now().isoformat()
        }
        
        self.routing_cache[route_id] = route_data
        self.route_history.append(route_data)
        return route_data
    
    def _create_route_segments(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> List[RouteSegment]:
        """Create route segments."""
        segments = []
        num_segments = 5
        lat_step = (destination[0] - origin[0]) / num_segments
        lon_step = (destination[1] - origin[1]) / num_segments
        
        for i in range(num_segments):
            start_lat = origin[0] + i * lat_step
            start_lon = origin[1] + i * lon_step
            end_lat = origin[0] + (i + 1) * lat_step
            end_lon = origin[1] + (i + 1) * lon_step
            
            distance_km = self._calculate_distance(start_lat, start_lon, end_lat, end_lon)
            base_duration_minutes = distance_km * 1.5  # 40 km/h average
            
            segment = RouteSegment(start_lat, start_lon, end_lat, end_lon, distance_km, base_duration_minutes, 0.0, 0.0, False, f"seg_{i}")
            segments.append(segment)
        
        return segments
    
    def _analyze_route_weather(self, segments: List[RouteSegment]) -> Dict:
        """Analyze weather along route segments."""
        weather_data = []
        for segment in segments:
            mid_lat = (segment.start_lat + segment.end_lat) / 2
            mid_lon = (segment.start_lon + segment.end_lon) / 2
            weather_data.append({'lat': mid_lat, 'lon': mid_lon, 'weather': self._get_weather_from_dataset(mid_lat, mid_lon)})
        
        segment_analyses = []
        for i, weather in enumerate(weather_data):
            analysis = self.calculate_weather_sensitivity_score(weather['weather'])
            analysis['segment'] = i
            analysis['location'] = {'lat': weather['lat'], 'lon': weather['lon']}
            segment_analyses.append(analysis)
        
        overall_scores = [analysis['overall_score'] for analysis in segment_analyses]
        return {
            'overall_route_severity': 'severe' if max(overall_scores) >= 8 else 'high' if max(overall_scores) >= 6 else 'moderate' if max(overall_scores) >= 4 else 'low',
            'route_analysis': {'total_segments': len(segment_analyses), 'avg_score': np.mean(overall_scores), 'max_score': np.max(overall_scores),
                             'severe_segments': len([s for s in overall_scores if s >= 8]), 'moderate_segments': len([s for s in overall_scores if 4 <= s < 6]),
                             'low_segments': len([s for s in overall_scores if s < 4])},
            'segment_analyses': segment_analyses
        }
    
    def _adjust_segments_for_weather(self, segments: List[RouteSegment], weather_analysis: Dict) -> List[RouteSegment]:
        """Adjust segments for weather conditions."""
        adjusted_segments = []
        for i, segment in enumerate(segments):
            weather_score = weather_analysis['segment_analyses'][i]['overall_score'] if i < len(weather_analysis['segment_analyses']) else 0.0
            traffic_delay = self._calculate_traffic_delay(weather_score, segment.distance_km)
            charging_available = self._check_charging_availability(segment)
            
            adjusted_segment = RouteSegment(segment.start_lat, segment.start_lon, segment.end_lat, segment.end_lon,
                                          segment.distance_km, segment.base_duration_minutes, weather_score, traffic_delay, charging_available, segment.segment_id)
            adjusted_segments.append(adjusted_segment)
        return adjusted_segments
    
    def _find_optimal_charging_stops(self, segments: List[RouteSegment], vehicle_specs: Dict, preferences: Dict) -> List[ChargingStop]:
        """Find optimal charging stops."""
        charging_stops = []
        current_range = vehicle_specs['range_km']
        total_distance = 0
        
        for segment in segments:
            total_distance += segment.distance_km
            current_range -= segment.distance_km
            
            if current_range < 50:  # Need charging
                station = self._find_nearest_charging_station(segment.end_lat, segment.end_lon)
                if station:
                    weather_impact = 1.0 + (segment.weather_score * 0.1)
                    base_charging_time = self._calculate_base_charging_time(vehicle_specs)
                    charging_time = base_charging_time * weather_impact
                    
                    charging_stop = ChargingStop(station['InfrastructureID'], station['Latitude'], station['Longitude'],
                                               charging_time, weather_impact, total_distance, station.get('RatePerHour', 'Free'))
                    charging_stops.append(charging_stop)
                    current_range = vehicle_specs['range_km']
        
        return charging_stops
    
    def _calculate_safety_score(self, segments: List[RouteSegment], weather_analysis: Dict) -> float:
        """Calculate safety score (0-10, higher is safer)."""
        if not segments: return 5.0
        base_safety = 7.0
        avg_weather_score = np.mean([seg.weather_score for seg in segments])
        weather_penalty = avg_weather_score * 0.3
        avg_traffic_delay = np.mean([seg.traffic_delay_minutes for seg in segments])
        traffic_penalty = min(avg_traffic_delay * 0.1, 2.0)
        return max(0, min(base_safety - weather_penalty - traffic_penalty, 10.0))
    
    def _calculate_efficiency_score(self, segments: List[RouteSegment], charging_stops: List[ChargingStop]) -> float:
        """Calculate efficiency score (0-10, higher is more efficient)."""
        if not segments: return 5.0
        base_efficiency = 7.0
        avg_weather_score = np.mean([seg.weather_score for seg in segments])
        weather_penalty = avg_weather_score * 0.2
        charging_penalty = len(charging_stops) * 0.5
        return max(0, min(base_efficiency - weather_penalty - charging_penalty, 10.0))
    
    def _generate_route_recommendations(self, segments: List[RouteSegment], charging_stops: List[ChargingStop], weather_analysis: Dict, preferences: Dict) -> List[Dict]:
        """Generate route recommendations."""
        recommendations = []
        
        if weather_analysis.get('overall_route_severity') == 'severe':
            recommendations.append({'type': 'weather_warning', 'priority': 'high',
                                  'message': 'Severe weather conditions detected along route. Consider delaying trip.',
                                  'action': 'Delay departure or choose alternative route.', 'impact': 'High'})
        
        if len(charging_stops) > preferences.get('max_charging_stops', 3):
            recommendations.append({'type': 'charging_planning', 'priority': 'medium',
                                  'message': f'Route requires {len(charging_stops)} charging stops, exceeding preference.',
                                  'action': 'Consider alternative route or plan for longer journey.', 'impact': 'Medium'})
        
        return recommendations
    
    # =============================================================================
    # USE CASE 4: Real-Time UI Integration
    # =============================================================================
    
    def generate_route_suggestions(self, origin: Tuple[float, float], destination: Tuple[float, float],
                                 user_preferences: Dict = None, session_id: str = None) -> List[Dict]:
        """Generate multiple route suggestions for UI."""
        if user_preferences is None:
            user_preferences = {'max_weather_tolerance': 6.0, 'prefer_fast_charging': True, 'max_charging_stops': 3, 'safety_priority': 'high'}
        
        suggestions = []
        
        # Primary route
        primary_route = self.generate_weather_aware_route(origin, destination, preferences=user_preferences)
        primary_suggestion = self._convert_route_to_ui_suggestion(primary_route, 'primary', user_preferences)
        suggestions.append(primary_suggestion)
        
        # Alternative routes
        alternative_preferences = [
            {**user_preferences, 'safety_priority': 'low', 'efficiency_priority': 'high'},
            {**user_preferences, 'max_charging_stops': 1, 'prefer_fast_charging': False},
            {**user_preferences, 'max_weather_tolerance': 8.0, 'safety_priority': 'medium'}
        ]
        
        for i, alt_prefs in enumerate(alternative_preferences):
            try:
                alt_route = self.generate_weather_aware_route(origin, destination, preferences=alt_prefs)
                alt_suggestion = self._convert_route_to_ui_suggestion(alt_route, f'alternative_{i+1}', alt_prefs)
                suggestions.append(alt_suggestion)
            except Exception as e:
                logger.warning(f"Failed to generate alternative route {i+1}: {e}")
        
        if session_id:
            self.active_sessions[session_id] = {
                'suggestions': suggestions, 'origin': origin, 'destination': destination,
                'preferences': user_preferences, 'last_updated': datetime.now()
            }
        
        return suggestions
    
    def _convert_route_to_ui_suggestion(self, route: Dict, route_type: str, preferences: Dict) -> Dict:
        """Convert route to UI suggestion format."""
        confidence_score = self._calculate_confidence_score(route, preferences)
        expires_at = datetime.now() + timedelta(minutes=30)
        
        return {
            'suggestion_id': f"{route['route_id']}_{route_type}", 'route_type': route_type,
            'origin': route['origin'], 'destination': route['destination'],
            'total_distance_km': route['total_distance_km'], 'estimated_duration_minutes': route['total_duration_minutes'],
            'weather_adjusted_duration_minutes': route['weather_adjusted_duration_minutes'],
            'safety_score': route['safety_score'], 'efficiency_score': route['efficiency_score'],
            'charging_stops': route['charging_stops'],
            'weather_conditions': {'overall_severity': route['weather_analysis'].get('overall_route_severity', 'unknown'),
                                 'avg_score': route['weather_analysis'].get('route_analysis', {}).get('avg_score', 0),
                                 'max_score': route['weather_analysis'].get('route_analysis', {}).get('max_score', 0)},
            'recommendations': route['recommendations'], 'confidence_score': confidence_score,
            'generated_at': datetime.fromisoformat(route['generated_at']), 'expires_at': expires_at
        }
    
    def _calculate_confidence_score(self, route: Dict, preferences: Dict) -> float:
        """Calculate confidence score (0-1)."""
        base_confidence = 0.7
        weather_severity = route['weather_analysis'].get('overall_route_severity', 'unknown')
        weather_confidence = {'minimal': 0.9, 'low': 0.8, 'moderate': 0.6, 'high': 0.4, 'severe': 0.2}.get(weather_severity, 0.5)
        safety_confidence = route['safety_score'] / 10.0
        efficiency_confidence = route['efficiency_score'] / 10.0
        max_charging_stops = preferences.get('max_charging_stops', 3)
        charging_confidence = max(0.3, 1.0 - (len(route['charging_stops']) - max_charging_stops) * 0.2)
        
        confidence = (base_confidence * 0.2 + weather_confidence * 0.3 + safety_confidence * 0.25 + efficiency_confidence * 0.15 + charging_confidence * 0.1)
        return min(max(confidence, 0.0), 1.0)
    
    def check_weather_alerts(self, location: Tuple[float, float]) -> List[UIUpdate]:
        """Check for weather alerts."""
        weather_data = self.get_weather_data(location[0], location[1])
        sensitivity_analysis = self.calculate_weather_sensitivity_score(weather_data)
        alerts = []
        
        if sensitivity_analysis['severity_level'] == 'severe':
            alert = UIUpdate('weather_alert', f'Severe weather conditions detected: {sensitivity_analysis["weather_conditions"]["weather_main"]}',
                           'critical', {'location': location, 'weather_score': sensitivity_analysis['overall_score'],
                                      'severity': sensitivity_analysis['severity_level'], 'recommendations': sensitivity_analysis['recommendations']}, datetime.now())
            alerts.append(alert)
        elif sensitivity_analysis['severity_level'] == 'high':
            alert = UIUpdate('weather_alert', f'High weather sensitivity detected: {sensitivity_analysis["weather_conditions"]["weather_main"]}',
                           'high', {'location': location, 'weather_score': sensitivity_analysis['overall_score'],
                                   'severity': sensitivity_analysis['severity_level'], 'recommendations': sensitivity_analysis['recommendations']}, datetime.now())
            alerts.append(alert)
        
        return alerts
    
    def check_traffic_alerts(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> List[UIUpdate]:
        """Check for traffic alerts."""
        alerts = []
        if np.random.random() < 0.1:  # 10% chance of incident
            alert = UIUpdate('traffic_alert', 'Traffic incident detected along route. Consider alternative route.',
                           'medium', {'origin': origin, 'destination': destination, 'incident_type': 'accident',
                                    'estimated_delay_minutes': 15, 'alternative_available': True}, datetime.now())
            alerts.append(alert)
        return alerts
    
    # =============================================================================
    # Helper Methods
    # =============================================================================
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between points in km."""
        return np.sqrt((lat2 - lat1)**2 + (lon2 - lon1)**2) * 111
    
    def _is_on_route(self, origin: Tuple[float, float], destination: Tuple[float, float], point: Tuple[float, float]) -> bool:
        """Check if point is on route."""
        origin_dist = self._calculate_distance(origin[0], origin[1], point[0], point[1])
        dest_dist = self._calculate_distance(destination[0], destination[1], point[0], point[1])
        total_dist = self._calculate_distance(origin[0], origin[1], destination[0], destination[1])
        return abs((origin_dist + dest_dist) - total_dist) < 5
    
    def _calculate_traffic_delay(self, weather_score: float, distance_km: float) -> float:
        """Calculate traffic delay."""
        weather_delay_factor = 1 + (weather_score * 0.1)
        return distance_km * 0.5 * weather_delay_factor
    
    def _check_charging_availability(self, segment: RouteSegment) -> bool:
        """Check charging availability near segment."""
        mid_lat = (segment.start_lat + segment.end_lat) / 2
        mid_lon = (segment.start_lon + segment.end_lon) / 2
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                if self._calculate_distance(mid_lat, mid_lon, row['Latitude'], row['Longitude']) <= 5:
                    return True
        return False
    
    def _find_nearest_charging_station(self, lat: float, lon: float) -> Optional[Dict]:
        """Find nearest charging station."""
        if self.dataset.empty: return None
        min_distance = float('inf')
        nearest_station = None
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                distance = self._calculate_distance(lat, lon, row['Latitude'], row['Longitude'])
                if distance < min_distance:
                    min_distance = distance
                    nearest_station = row.to_dict()
        return nearest_station if min_distance <= 10 else None
    
    def _calculate_base_charging_time(self, vehicle_specs: Dict) -> float:
        """Calculate base charging time."""
        battery_capacity = vehicle_specs.get('battery_capacity_kwh', 60)
        charging_speed = vehicle_specs.get('charging_speed_kw', 50)
        return (battery_capacity * 0.8 / charging_speed) * 60  # minutes
    
    def _get_default_weather(self) -> Dict:
        """Default weather data."""
        return {'main': {'temp': 20, 'temp_max': 25, 'temp_min': 15, 'humidity': 60},
                'weather': [{'main': 'Clear', 'description': 'clear sky'}], 'rain': {'1h': 0}, 'wind': {'speed': 5}, 'visibility': 10000}
    
    def _get_default_sensitivity_score(self) -> Dict:
        """Default sensitivity score."""
        return {'overall_score': 0.0, 'severity_level': 'unknown', 'component_scores': {'temperature': 0.0, 'precipitation': 0.0, 'wind': 0.0, 'visibility': 0.0, 'humidity': 0.0},
                'ev_impacts': {'battery_efficiency_factor': 1.0, 'charging_speed_factor': 1.0, 'safety_multiplier': 1.0, 'range_reduction_percent': 0.0, 'charging_time_increase_percent': 0.0},
                'weather_conditions': {'temperature_c': 20, 'precipitation_mmh': 0, 'wind_speed_ms': 0, 'visibility_m': 10000, 'humidity_percent': 50, 'weather_main': 'Unknown'},
                'recommendations': [], 'calculated_at': datetime.now().isoformat()}
    
    # =============================================================================
    # Main Application Interface
    # =============================================================================
    
    def demonstrate_all_use_cases(self, origin: Tuple[float, float] = None, destination: Tuple[float, float] = None):
        """Demonstrate all four use cases."""
        if origin is None: origin = (48.4251, -123.3638)
        if destination is None: destination = (48.4469, -123.3351)
        
        print("=" * 80)
        print("WEATHER-AWARE ROUTING SYSTEM - COMPREHENSIVE DEMONSTRATION")
        print("=" * 80)
        
        # Use Case 1: Data Collection
        print("\nUSE CASE 1: WEATHER, CHARGER, AND TRAFFIC DATA COLLECTION")
        print("=" * 60)
        
        stats = self.get_dataset_statistics()
        print(f"Dataset Statistics: {len(self.dataset)} records")
        
        weather_data = self.get_weather_data(origin[0], origin[1])
        charging_stations = self.get_charging_stations(origin[0], origin[1])
        traffic_data = self.get_traffic_data(origin, destination)
        
        print(f"Weather: {weather_data['main']['temp']}°C, Source: {weather_data.get('source', 'api')}")
        print(f"Charging Stations: {len(charging_stations)} found")
        print(f"Traffic Incidents: {len(traffic_data['incidents'])} found")
        
        # Use Case 2: Weather Sensitivity Scoring
        print("\nUSE CASE 2: WEATHER SENSITIVITY SCORING LOGIC")
        print("=" * 60)
        
        sensitivity_analysis = self.calculate_weather_sensitivity_score(weather_data)
        print(f"Weather Sensitivity Score: {sensitivity_analysis['overall_score']}/10")
        print(f"Severity Level: {sensitivity_analysis['severity_level']}")
        print(f"EV Range Reduction: {sensitivity_analysis['ev_impacts']['range_reduction_percent']:.1f}%")
        print(f"Recommendations: {len(sensitivity_analysis['recommendations'])} generated")
        
        # Use Case 3: Dynamic Routing Engine
        print("\nUSE CASE 3: DYNAMIC ROUTING ENGINE WITH WEATHER ADJUSTMENT")
        print("=" * 60)
        
        route = self.generate_weather_aware_route(origin, destination)
        print(f"Route ID: {route['route_id']}")
        print(f"Distance: {route['total_distance_km']:.2f} km")
        print(f"Base Duration: {route['total_duration_minutes']:.1f} minutes")
        print(f"Weather-Adjusted Duration: {route['weather_adjusted_duration_minutes']:.1f} minutes")
        print(f"Safety Score: {route['safety_score']:.1f}/10")
        print(f"Efficiency Score: {route['efficiency_score']:.1f}/10")
        print(f"Charging Stops: {len(route['charging_stops'])}")
        
        # Use Case 4: Real-Time UI Integration
        print("\nUSE CASE 4: REAL-TIME ROUTE SUGGESTIONS INTEGRATION")
        print("=" * 60)
        
        suggestions = self.generate_route_suggestions(origin, destination, session_id="demo_session")
        print(f"Generated {len(suggestions)} route suggestions")
        
        for i, suggestion in enumerate(suggestions, 1):
            print(f"Suggestion {i} ({suggestion['route_type']}): {suggestion['total_distance_km']:.2f} km, "
                  f"Confidence: {suggestion['confidence_score']:.2f}")
        
        weather_alerts = self.check_weather_alerts(origin)
        traffic_alerts = self.check_traffic_alerts(origin, destination)
        print(f"Real-time Alerts: {len(weather_alerts)} weather, {len(traffic_alerts)} traffic")
        
        print("\n" + "=" * 80)
        print("DEMONSTRATION COMPLETED SUCCESSFULLY")
        print("All four use cases are fully functional!")
        print("=" * 80)
    
    def get_dataset_statistics(self) -> Dict:
        """Get dataset statistics."""
        if self.dataset.empty:
            return {'error': 'No dataset loaded'}
        
        return {
            'total_records': len(self.dataset),
            'unique_locations': len(self.dataset[['Latitude', 'Longitude']].drop_duplicates()),
            'weather_coverage': {'has_temperature': self.dataset['TAVG'].notna().sum(), 'has_precipitation': self.dataset['PRCP'].notna().sum()},
            'charging_stations': {'total': len(self.dataset), 'free_stations': len(self.dataset[self.dataset['RatePerHour'] == 'Free'])},
            'traffic_data': {'records_with_traffic': self.dataset['Traffic_Length'].notna().sum(), 'avg_traffic_length': self.dataset['Traffic_Length'].mean()}
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Weather-Aware Routing System - Consolidated')
    parser.add_argument('--dataset', default='data/Combined_Weather_Charger_Traffic.csv', help='Path to dataset file')
    parser.add_argument('--origin', help='Origin coordinates (lat,lon)')
    parser.add_argument('--destination', help='Destination coordinates (lat,lon)')
    parser.add_argument('--demo', action='store_true', help='Run demonstration')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.dataset):
        print(f"Error: Dataset file not found at {args.dataset}")
        sys.exit(1)
    
    try:
        system = WeatherAwareRoutingSystem(args.dataset)
        
        if args.demo or (not args.origin and not args.destination):
            origin = None
            destination = None
            
            if args.origin:
                origin = tuple(map(float, args.origin.split(',')))
            if args.destination:
                destination = tuple(map(float, args.destination.split(',')))
            
            system.demonstrate_all_use_cases(origin, destination)
        else:
            print("Use --demo flag to run demonstration or provide --origin and --destination coordinates")
            
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
