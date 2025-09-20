"""
Weather-Aware Routing System
Comprehensive solution for all four use cases:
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
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import openrouteservice
from geopy.distance import geodesic
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WeatherAwareRoutingSystem:
    """
    Comprehensive weather-aware routing system for electric vehicles.
    Integrates weather data, charging stations, and traffic information
    to provide optimal routing recommendations.
    """
    
    def __init__(self, config_path: str = "config/api_keys.yaml"):
        """Initialize the routing system with API configurations."""
        self.load_config(config_path)
        self.ors_client = openrouteservice.Client(key=self.api_keys.get('openrouteservice', ''))
        self.weather_cache = {}
        self.charger_cache = {}
        
    def load_config(self, config_path: str):
        """Load API keys and configuration settings."""
        try:
            with open(config_path, 'r') as file:
                self.api_keys = yaml.safe_load(file) or {}
        except FileNotFoundError:
            logger.warning(f"Config file {config_path} not found. Using empty config.")
            self.api_keys = {}
    
    # =============================================================================
    # USE CASE 1: Weather, Charger, and Traffic Data Collection via APIs
    # =============================================================================
    
    def get_weather_data(self, lat: float, lon: float, cache: bool = True) -> Dict:
        """
        Fetch current weather data for given coordinates.
        
        Args:
            lat: Latitude
            lon: Longitude
            cache: Whether to use cached data if available
            
        Returns:
            Dictionary containing weather information
        """
        cache_key = f"{lat:.4f},{lon:.4f}"
        
        if cache and cache_key in self.weather_cache:
            cached_data = self.weather_cache[cache_key]
            # Check if cache is still valid (within 10 minutes)
            if datetime.now() - cached_data['timestamp'] < timedelta(minutes=10):
                return cached_data['data']
        
        try:
            url = f"http://api.openweathermap.org/data/2.5/weather"
            params = {
                'lat': lat,
                'lon': lon,
                'appid': self.api_keys.get('openweathermap', ''),
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            weather_data = response.json()
            
            # Cache the result
            if cache:
                self.weather_cache[cache_key] = {
                    'data': weather_data,
                    'timestamp': datetime.now()
                }
            
            return weather_data
            
        except requests.RequestException as e:
            logger.error(f"Error fetching weather data: {e}")
            return self._get_fallback_weather_data()
    
    def get_charging_stations(self, lat: float, lon: float, radius_km: float = 50) -> List[Dict]:
        """
        Fetch charging stations near given coordinates.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of charging station dictionaries
        """
        cache_key = f"{lat:.4f},{lon:.4f},{radius_km}"
        
        if cache_key in self.charger_cache:
            cached_data = self.charger_cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < timedelta(hours=1):
                return cached_data['data']
        
        try:
            url = "https://api.openchargemap.io/v3/poi/"
            params = {
                'output': 'json',
                'latitude': lat,
                'longitude': lon,
                'distance': radius_km,
                'maxresults': 20,
                'key': self.api_keys.get('openchargemap', '')
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            stations = response.json()
            
            # Cache the result
            self.charger_cache[cache_key] = {
                'data': stations,
                'timestamp': datetime.now()
            }
            
            return stations
            
        except requests.RequestException as e:
            logger.error(f"Error fetching charging stations: {e}")
            return []
    
    def get_traffic_data(self, origin: Tuple[float, float], 
                        destination: Tuple[float, float]) -> Dict:
        """
        Fetch traffic data for route between origin and destination.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            
        Returns:
            Dictionary containing traffic information
        """
        try:
            # Using TomTom Traffic API
            bbox = f"{origin[1]},{origin[0]},{destination[1]},{destination[0]}"
            url = "https://api.tomtom.com/traffic/services/4/incidentDetails"
            params = {
                'bbox': bbox,
                'key': self.api_keys.get('tomtom', '')
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Error fetching traffic data: {e}")
            return {'incidents': []}
    
    def collect_route_data(self, origin: Tuple[float, float], 
                          destination: Tuple[float, float]) -> Dict:
        """
        Collect comprehensive data for a route including weather, chargers, and traffic.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            
        Returns:
            Dictionary containing all collected data
        """
        logger.info(f"Collecting data for route from {origin} to {destination}")
        
        # Get route waypoints
        route = self.get_route_waypoints(origin, destination)
        
        # Collect weather data along route
        weather_data = []
        for waypoint in route['waypoints']:
            weather = self.get_weather_data(waypoint['lat'], waypoint['lon'])
            weather_data.append({
                'lat': waypoint['lat'],
                'lon': waypoint['lon'],
                'weather': weather
            })
        
        # Get charging stations near destination
        charging_stations = self.get_charging_stations(destination[0], destination[1])
        
        # Get traffic data
        traffic_data = self.get_traffic_data(origin, destination)
        
        return {
            'route': route,
            'weather_data': weather_data,
            'charging_stations': charging_stations,
            'traffic_data': traffic_data,
            'timestamp': datetime.now().isoformat()
        }
    
    def get_route_waypoints(self, origin: Tuple[float, float], 
                           destination: Tuple[float, float]) -> Dict:
        """
        Get route waypoints using OpenRouteService.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            
        Returns:
            Dictionary containing route information and waypoints
        """
        try:
            route = self.ors_client.directions(
                coordinates=[origin, destination],
                profile='driving-car',
                format='geojson',
                options={'continue_straight': False}
            )
            
            # Extract waypoints from route geometry
            coordinates = route['features'][0]['geometry']['coordinates']
            waypoints = [{'lat': coord[1], 'lon': coord[0]} for coord in coordinates[::5]]  # Sample every 5th point
            
            return {
                'waypoints': waypoints,
                'total_distance': route['features'][0]['properties']['summary']['distance'],
                'total_duration': route['features'][0]['properties']['summary']['duration'],
                'geometry': route['features'][0]['geometry']
            }
            
        except Exception as e:
            logger.error(f"Error getting route waypoints: {e}")
            return {
                'waypoints': [{'lat': origin[0], 'lon': origin[1]}, {'lat': destination[0], 'lon': destination[1]}],
                'total_distance': 0,
                'total_duration': 0,
                'geometry': None
            }
    
    # =============================================================================
    # USE CASE 2: Weather Sensitivity Scoring Logic for EV Routes
    # =============================================================================
    
    def calculate_weather_sensitivity_score(self, weather_data: Dict) -> float:
        """
        Calculate weather sensitivity score based on weather conditions.
        
        Args:
            weather_data: Weather data dictionary
            
        Returns:
            Weather sensitivity score (0-10, higher = more sensitive)
        """
        if not weather_data or 'main' not in weather_data:
            return 0.0
        
        score = 0.0
        main = weather_data['main']
        weather = weather_data.get('weather', [{}])[0]
        
        # Temperature sensitivity
        temp = main.get('temp', 20)
        if temp < 0 or temp > 35:
            score += 3.0
        elif temp < 5 or temp > 30:
            score += 2.0
        elif temp < 10 or temp > 25:
            score += 1.0
        
        # Precipitation sensitivity
        if 'rain' in weather_data:
            rain_1h = weather_data['rain'].get('1h', 0)
            if rain_1h > 10:
                score += 3.0
            elif rain_1h > 5:
                score += 2.0
            elif rain_1h > 1:
                score += 1.0
        
        # Wind sensitivity
        wind_speed = weather_data.get('wind', {}).get('speed', 0)
        if wind_speed > 15:
            score += 2.0
        elif wind_speed > 10:
            score += 1.0
        
        # Weather condition sensitivity
        weather_main = weather.get('main', '').lower()
        if weather_main in ['thunderstorm', 'squall']:
            score += 4.0
        elif weather_main in ['drizzle', 'rain']:
            score += 2.0
        elif weather_main in ['snow', 'mist', 'fog']:
            score += 3.0
        
        # Visibility sensitivity
        visibility = weather_data.get('visibility', 10000)
        if visibility < 1000:
            score += 3.0
        elif visibility < 5000:
            score += 1.0
        
        return min(score, 10.0)  # Cap at 10
    
    def calculate_route_weather_score(self, weather_data_list: List[Dict]) -> Dict:
        """
        Calculate overall weather sensitivity score for entire route.
        
        Args:
            weather_data_list: List of weather data dictionaries along route
            
        Returns:
            Dictionary containing route weather analysis
        """
        if not weather_data_list:
            return {'overall_score': 0.0, 'max_score': 0.0, 'avg_score': 0.0, 'segments': []}
        
        segment_scores = []
        for i, weather_data in enumerate(weather_data_list):
            score = self.calculate_weather_sensitivity_score(weather_data['weather'])
            segment_scores.append({
                'segment': i,
                'lat': weather_data['lat'],
                'lon': weather_data['lon'],
                'score': score,
                'weather_condition': weather_data['weather'].get('weather', [{}])[0].get('main', 'Unknown')
            })
        
        overall_score = max(segment_scores, key=lambda x: x['score'])['score']
        avg_score = np.mean([s['score'] for s in segment_scores])
        
        return {
            'overall_score': overall_score,
            'max_score': max([s['score'] for s in segment_scores]),
            'avg_score': avg_score,
            'segments': segment_scores
        }
    
    # =============================================================================
    # USE CASE 3: Dynamic Routing Engine with Weather Adjustment
    # =============================================================================
    
    def calculate_weather_adjusted_duration(self, base_duration: float, 
                                          weather_score: float) -> float:
        """
        Calculate weather-adjusted travel duration.
        
        Args:
            base_duration: Base travel duration in seconds
            weather_score: Weather sensitivity score (0-10)
            
        Returns:
            Adjusted duration in seconds
        """
        # Weather impact factors
        if weather_score >= 8:
            multiplier = 1.4  # 40% increase for severe weather
        elif weather_score >= 6:
            multiplier = 1.25  # 25% increase for bad weather
        elif weather_score >= 4:
            multiplier = 1.15  # 15% increase for moderate weather
        elif weather_score >= 2:
            multiplier = 1.05  # 5% increase for light weather impact
        else:
            multiplier = 1.0  # No impact
        
        return base_duration * multiplier
    
    def find_optimal_charging_stops(self, route_data: Dict, 
                                   vehicle_range_km: float = 300) -> List[Dict]:
        """
        Find optimal charging stops along route considering weather and range.
        
        Args:
            route_data: Route data dictionary
            vehicle_range_km: Vehicle range in kilometers
            
        Returns:
            List of optimal charging stops
        """
        waypoints = route_data['route']['waypoints']
        weather_data = route_data['weather_data']
        charging_stations = route_data['charging_stations']
        
        if not waypoints or not charging_stations:
            return []
        
        optimal_stops = []
        current_range = vehicle_range_km
        total_distance = 0
        
        for i, waypoint in enumerate(waypoints):
            if i == 0:
                continue  # Skip origin
            
            # Calculate distance to next waypoint
            prev_waypoint = waypoints[i-1]
            distance = geodesic(
                (prev_waypoint['lat'], prev_waypoint['lon']),
                (waypoint['lat'], waypoint['lon'])
            ).kilometers
            
            total_distance += distance
            current_range -= distance
            
            # Check if we need to charge
            if current_range < 50:  # Reserve 50km buffer
                # Find nearest charging station
                nearest_station = self._find_nearest_charging_station(
                    waypoint['lat'], waypoint['lon'], charging_stations
                )
                
                if nearest_station:
                    # Calculate weather impact on charging
                    weather_score = 0
                    if i < len(weather_data):
                        weather_score = self.calculate_weather_sensitivity_score(
                            weather_data[i]['weather']
                        )
                    
                    charging_time = self._calculate_charging_time(weather_score)
                    
                    optimal_stops.append({
                        'station': nearest_station,
                        'location': waypoint,
                        'distance_from_origin': total_distance,
                        'weather_score': weather_score,
                        'estimated_charging_time': charging_time,
                        'reason': 'Range requirement'
                    })
                    
                    current_range = vehicle_range_km  # Reset range after charging
        
        return optimal_stops
    
    def generate_weather_aware_routes(self, origin: Tuple[float, float], 
                                    destination: Tuple[float, float],
                                    vehicle_range_km: float = 300) -> Dict:
        """
        Generate weather-aware routing recommendations.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            vehicle_range_km: Vehicle range in kilometers
            
        Returns:
            Dictionary containing routing recommendations
        """
        logger.info("Generating weather-aware routes")
        
        # Collect all necessary data
        route_data = self.collect_route_data(origin, destination)
        
        # Calculate weather scores
        weather_analysis = self.calculate_route_weather_score(route_data['weather_data'])
        
        # Calculate weather-adjusted duration
        base_duration = route_data['route']['total_duration']
        adjusted_duration = self.calculate_weather_adjusted_duration(
            base_duration, weather_analysis['overall_score']
        )
        
        # Find optimal charging stops
        charging_stops = self.find_optimal_charging_stops(route_data, vehicle_range_km)
        
        # Generate recommendations
        recommendations = self._generate_routing_recommendations(
            weather_analysis, adjusted_duration, charging_stops
        )
        
        return {
            'origin': origin,
            'destination': destination,
            'route_data': route_data,
            'weather_analysis': weather_analysis,
            'adjusted_duration': adjusted_duration,
            'charging_stops': charging_stops,
            'recommendations': recommendations,
            'generated_at': datetime.now().isoformat()
        }
    
    # =============================================================================
    # USE CASE 4: Real-Time Route Suggestions Integration
    # =============================================================================
    
    def get_real_time_suggestions(self, origin: Tuple[float, float], 
                                destination: Tuple[float, float],
                                preferences: Dict = None) -> Dict:
        """
        Get real-time route suggestions with weather awareness.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            preferences: User preferences for routing
            
        Returns:
            Dictionary containing real-time suggestions
        """
        if preferences is None:
            preferences = {
                'vehicle_range_km': 300,
                'max_weather_tolerance': 5.0,
                'prefer_charging_stops': True,
                'avoid_severe_weather': True
            }
        
        # Generate weather-aware routes
        routing_data = self.generate_weather_aware_routes(
            origin, destination, preferences['vehicle_range_km']
        )
        
        # Filter based on preferences
        filtered_routes = self._filter_routes_by_preferences(
            routing_data, preferences
        )
        
        # Generate real-time suggestions
        suggestions = self._generate_real_time_suggestions(
            filtered_routes, preferences
        )
        
        return {
            'suggestions': suggestions,
            'routing_data': routing_data,
            'preferences': preferences,
            'timestamp': datetime.now().isoformat()
        }
    
    def update_route_with_real_time_data(self, route_id: str, 
                                       current_location: Tuple[float, float]) -> Dict:
        """
        Update existing route with real-time data.
        
        Args:
            route_id: Unique route identifier
            current_location: Current vehicle location
            
        Returns:
            Updated route information
        """
        # This would typically interact with a database or cache
        # For now, we'll simulate the update
        logger.info(f"Updating route {route_id} with current location {current_location}")
        
        # Get fresh weather data for current location
        current_weather = self.get_weather_data(current_location[0], current_location[1])
        
        return {
            'route_id': route_id,
            'current_location': current_location,
            'current_weather': current_weather,
            'updated_at': datetime.now().isoformat()
        }
    
    # =============================================================================
    # Helper Methods
    # =============================================================================
    
    def _get_fallback_weather_data(self) -> Dict:
        """Get fallback weather data when API fails."""
        return {
            'main': {'temp': 20, 'humidity': 50},
            'weather': [{'main': 'Clear', 'description': 'clear sky'}],
            'wind': {'speed': 5},
            'visibility': 10000
        }
    
    def _find_nearest_charging_station(self, lat: float, lon: float, 
                                     stations: List[Dict]) -> Optional[Dict]:
        """Find the nearest charging station to given coordinates."""
        if not stations:
            return None
        
        min_distance = float('inf')
        nearest_station = None
        
        for station in stations:
            station_lat = station.get('AddressInfo', {}).get('Latitude')
            station_lon = station.get('AddressInfo', {}).get('Longitude')
            
            if station_lat and station_lon:
                distance = geodesic((lat, lon), (station_lat, station_lon)).kilometers
                if distance < min_distance:
                    min_distance = distance
                    nearest_station = station
        
        return nearest_station
    
    def _calculate_charging_time(self, weather_score: float) -> float:
        """Calculate estimated charging time based on weather conditions."""
        base_time = 30  # Base charging time in minutes
        
        # Weather impact on charging efficiency
        if weather_score >= 6:
            multiplier = 1.3  # 30% longer in severe weather
        elif weather_score >= 4:
            multiplier = 1.15  # 15% longer in moderate weather
        else:
            multiplier = 1.0
        
        return base_time * multiplier
    
    def _generate_routing_recommendations(self, weather_analysis: Dict, 
                                        adjusted_duration: float,
                                        charging_stops: List[Dict]) -> List[Dict]:
        """Generate routing recommendations based on analysis."""
        recommendations = []
        
        # Weather-based recommendations
        if weather_analysis['overall_score'] >= 7:
            recommendations.append({
                'type': 'weather_warning',
                'priority': 'high',
                'message': 'Severe weather conditions detected. Consider delaying trip or taking alternative route.',
                'impact': 'High'
            })
        elif weather_analysis['overall_score'] >= 4:
            recommendations.append({
                'type': 'weather_caution',
                'priority': 'medium',
                'message': 'Moderate weather impact expected. Plan for longer travel time.',
                'impact': 'Medium'
            })
        
        # Charging recommendations
        if charging_stops:
            recommendations.append({
                'type': 'charging_plan',
                'priority': 'high',
                'message': f'Plan for {len(charging_stops)} charging stops along route.',
                'stops': charging_stops,
                'impact': 'Medium'
            })
        
        # Duration recommendations
        recommendations.append({
            'type': 'duration_adjustment',
            'priority': 'low',
            'message': f'Expected travel time: {adjusted_duration/60:.1f} minutes',
            'impact': 'Low'
        })
        
        return recommendations
    
    def _filter_routes_by_preferences(self, routing_data: Dict, 
                                    preferences: Dict) -> Dict:
        """Filter routes based on user preferences."""
        weather_score = routing_data['weather_analysis']['overall_score']
        
        # Check weather tolerance
        if preferences.get('avoid_severe_weather', True) and weather_score > preferences.get('max_weather_tolerance', 5.0):
            routing_data['recommendations'].append({
                'type': 'route_alternative',
                'priority': 'high',
                'message': 'Consider alternative route due to weather conditions',
                'impact': 'High'
            })
        
        return routing_data
    
    def _generate_real_time_suggestions(self, routing_data: Dict, 
                                      preferences: Dict) -> List[Dict]:
        """Generate real-time suggestions for the user."""
        suggestions = []
        
        # Add all recommendations as suggestions
        suggestions.extend(routing_data.get('recommendations', []))
        
        # Add charging stop suggestions
        for stop in routing_data.get('charging_stops', []):
            suggestions.append({
                'type': 'charging_reminder',
                'priority': 'medium',
                'message': f"Consider charging at {stop['station'].get('AddressInfo', {}).get('Title', 'Unknown Station')}",
                'location': stop['location'],
                'estimated_time': stop['estimated_charging_time']
            })
        
        return suggestions


# =============================================================================
# Example Usage and Testing
# =============================================================================

def main():
    """Example usage of the Weather-Aware Routing System."""
    
    # Initialize the system
    routing_system = WeatherAwareRoutingSystem()
    
    # Example coordinates (Victoria, BC area based on the dataset)
    origin = (48.4251, -123.3638)  # Victoria, BC
    destination = (48.4469, -123.3351)  # Another location in Victoria
    
    print("=== Weather-Aware Routing System Demo ===\n")
    
    # Use Case 1: Data Collection
    print("1. Collecting weather, charger, and traffic data...")
    route_data = routing_system.collect_route_data(origin, destination)
    print(f"   - Route waypoints: {len(route_data['route']['waypoints'])}")
    print(f"   - Weather data points: {len(route_data['weather_data'])}")
    print(f"   - Charging stations found: {len(route_data['charging_stations'])}")
    print(f"   - Traffic incidents: {len(route_data['traffic_data'].get('incidents', []))}")
    
    # Use Case 2: Weather Sensitivity Scoring
    print("\n2. Calculating weather sensitivity scores...")
    weather_analysis = routing_system.calculate_route_weather_score(route_data['weather_data'])
    print(f"   - Overall weather score: {weather_analysis['overall_score']:.2f}/10")
    print(f"   - Average weather score: {weather_analysis['avg_score']:.2f}/10")
    print(f"   - Maximum weather score: {weather_analysis['max_score']:.2f}/10")
    
    # Use Case 3: Dynamic Routing
    print("\n3. Generating weather-aware routes...")
    routing_recommendations = routing_system.generate_weather_aware_routes(origin, destination)
    print(f"   - Base duration: {routing_recommendations['route_data']['route']['total_duration']/60:.1f} minutes")
    print(f"   - Weather-adjusted duration: {routing_recommendations['adjusted_duration']/60:.1f} minutes")
    print(f"   - Charging stops recommended: {len(routing_recommendations['charging_stops'])}")
    
    # Use Case 4: Real-time Suggestions
    print("\n4. Generating real-time suggestions...")
    preferences = {
        'vehicle_range_km': 250,
        'max_weather_tolerance': 6.0,
        'prefer_charging_stops': True,
        'avoid_severe_weather': True
    }
    
    real_time_suggestions = routing_system.get_real_time_suggestions(origin, destination, preferences)
    print(f"   - Total suggestions: {len(real_time_suggestions['suggestions'])}")
    
    # Display recommendations
    print("\n=== Recommendations ===")
    for i, rec in enumerate(routing_recommendations['recommendations'], 1):
        print(f"{i}. [{rec['priority'].upper()}] {rec['message']}")
    
    print("\n=== Real-time Suggestions ===")
    for i, suggestion in enumerate(real_time_suggestions['suggestions'], 1):
        print(f"{i}. [{suggestion['priority'].upper()}] {suggestion['message']}")


if __name__ == "__main__":
    main()
