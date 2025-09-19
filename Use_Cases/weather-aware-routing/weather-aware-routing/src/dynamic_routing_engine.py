"""
Dynamic Routing Engine with Weather Adjustment
Builds intelligent routing system that adapts to weather conditions for EV routing
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
import json

logger = logging.getLogger(__name__)

@dataclass
class RouteSegment:
    """Represents a segment of a route with weather and traffic data."""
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
    """Represents a charging stop along the route."""
    station_id: str
    lat: float
    lon: float
    charging_time_minutes: float
    weather_impact_factor: float
    distance_from_origin_km: float
    station_type: str
    cost_per_hour: str

@dataclass
class RouteRecommendation:
    """Represents a complete route recommendation."""
    route_id: str
    origin: Tuple[float, float]
    destination: Tuple[float, float]
    total_distance_km: float
    total_duration_minutes: float
    weather_adjusted_duration_minutes: float
    segments: List[RouteSegment]
    charging_stops: List[ChargingStop]
    weather_analysis: Dict
    safety_score: float
    efficiency_score: float
    recommendations: List[Dict]
    generated_at: datetime

class DynamicRoutingEngine:
    """
    Advanced dynamic routing engine that adjusts routes based on weather conditions,
    charging station availability, and traffic patterns for electric vehicles.
    """
    
    def __init__(self, dataset_path: str = "data/Combined_Weather_Charger_Traffic.csv"):
        """Initialize the dynamic routing engine."""
        self.dataset = self.load_dataset(dataset_path)
        self.weather_scorer = None  # Will be initialized when needed
        self.routing_cache = {}
        self.route_history = []
        
    def load_dataset(self, dataset_path: str) -> pd.DataFrame:
        """Load the routing dataset."""
        try:
            df = pd.read_csv(dataset_path)
            logger.info(f"Loaded routing dataset with {len(df)} records")
            return df
        except FileNotFoundError:
            logger.error(f"Dataset not found at {dataset_path}")
            return pd.DataFrame()
    
    def set_weather_scorer(self, weather_scorer):
        """Set the weather sensitivity scorer."""
        self.weather_scorer = weather_scorer
    
    def generate_weather_aware_route(self, origin: Tuple[float, float], 
                                   destination: Tuple[float, float],
                                   vehicle_specs: Dict = None,
                                   preferences: Dict = None) -> RouteRecommendation:
        """
        Generate a weather-aware route with dynamic adjustments.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            vehicle_specs: Vehicle specifications (range, charging speed, etc.)
            preferences: User preferences for routing
            
        Returns:
            Complete route recommendation
        """
        if vehicle_specs is None:
            vehicle_specs = {
                'range_km': 300,
                'charging_speed_kw': 50,
                'battery_capacity_kwh': 60,
                'efficiency_wh_per_km': 200
            }
        
        if preferences is None:
            preferences = {
                'max_weather_tolerance': 6.0,
                'prefer_fast_charging': True,
                'avoid_tolls': False,
                'max_charging_stops': 3,
                'safety_priority': 'high'
            }
        
        logger.info(f"Generating weather-aware route from {origin} to {destination}")
        
        # Generate route ID
        route_id = f"route_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(origin + destination)) % 10000}"
        
        # Create route segments
        segments = self._create_route_segments(origin, destination)
        
        # Analyze weather for each segment
        weather_analysis = self._analyze_route_weather(segments)
        
        # Calculate weather-adjusted durations
        adjusted_segments = self._adjust_segments_for_weather(segments, weather_analysis)
        
        # Find optimal charging stops
        charging_stops = self._find_optimal_charging_stops(
            adjusted_segments, vehicle_specs, preferences
        )
        
        # Calculate route metrics
        total_distance = sum(seg.distance_km for seg in adjusted_segments)
        base_duration = sum(seg.base_duration_minutes for seg in adjusted_segments)
        weather_adjusted_duration = sum(seg.base_duration_minutes * (1 + seg.weather_score * 0.1) for seg in adjusted_segments)
        
        # Calculate safety and efficiency scores
        safety_score = self._calculate_safety_score(adjusted_segments, weather_analysis)
        efficiency_score = self._calculate_efficiency_score(adjusted_segments, charging_stops)
        
        # Generate recommendations
        recommendations = self._generate_route_recommendations(
            adjusted_segments, charging_stops, weather_analysis, preferences
        )
        
        # Create route recommendation
        route_recommendation = RouteRecommendation(
            route_id=route_id,
            origin=origin,
            destination=destination,
            total_distance_km=total_distance,
            total_duration_minutes=base_duration,
            weather_adjusted_duration_minutes=weather_adjusted_duration,
            segments=adjusted_segments,
            charging_stops=charging_stops,
            weather_analysis=weather_analysis,
            safety_score=safety_score,
            efficiency_score=efficiency_score,
            recommendations=recommendations,
            generated_at=datetime.now()
        )
        
        # Cache the route
        self.routing_cache[route_id] = route_recommendation
        self.route_history.append(route_recommendation)
        
        return route_recommendation
    
    def _create_route_segments(self, origin: Tuple[float, float], 
                             destination: Tuple[float, float]) -> List[RouteSegment]:
        """Create route segments between origin and destination."""
        segments = []
        
        # For this example, we'll create a simple straight-line route with waypoints
        # In a real implementation, this would use a routing service like OpenRouteService
        
        # Calculate intermediate waypoints
        num_segments = 5
        lat_step = (destination[0] - origin[0]) / num_segments
        lon_step = (destination[1] - origin[1]) / num_segments
        
        for i in range(num_segments):
            start_lat = origin[0] + i * lat_step
            start_lon = origin[1] + i * lon_step
            end_lat = origin[0] + (i + 1) * lat_step
            end_lon = origin[1] + (i + 1) * lon_step
            
            # Calculate distance (simplified)
            distance_km = self._calculate_distance(start_lat, start_lon, end_lat, end_lon)
            
            # Estimate base duration (simplified)
            base_duration_minutes = distance_km * 1.5  # Assume 40 km/h average speed
            
            segment = RouteSegment(
                start_lat=start_lat,
                start_lon=start_lon,
                end_lat=end_lat,
                end_lon=end_lon,
                distance_km=distance_km,
                base_duration_minutes=base_duration_minutes,
                weather_score=0.0,  # Will be calculated later
                traffic_delay_minutes=0.0,  # Will be calculated later
                charging_available=False,  # Will be determined later
                segment_id=f"seg_{i}"
            )
            segments.append(segment)
        
        return segments
    
    def _analyze_route_weather(self, segments: List[RouteSegment]) -> Dict:
        """Analyze weather conditions along the route segments."""
        if not self.weather_scorer:
            logger.warning("Weather scorer not set, using default weather analysis")
            return self._get_default_weather_analysis()
        
        weather_data = []
        for segment in segments:
            # Get weather data for segment midpoint
            mid_lat = (segment.start_lat + segment.end_lat) / 2
            mid_lon = (segment.start_lon + segment.end_lon) / 2
            
            # Create mock weather data based on dataset
            weather_data.append({
                'lat': mid_lat,
                'lon': mid_lon,
                'weather': self._get_weather_from_dataset(mid_lat, mid_lon)
            })
        
        return self.weather_scorer.analyze_route_weather_sensitivity(weather_data)
    
    def _get_weather_from_dataset(self, lat: float, lon: float) -> Dict:
        """Get weather data from the dataset for given coordinates."""
        if self.dataset.empty:
            return self._get_default_weather_data()
        
        # Find closest record in dataset
        distances = []
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                dist = np.sqrt((row['Latitude'] - lat)**2 + (row['Longitude'] - lon)**2)
                distances.append(dist)
            else:
                distances.append(float('inf'))
        
        if not distances or min(distances) == float('inf'):
            return self._get_default_weather_data()
        
        closest_idx = np.argmin(distances)
        closest_row = self.dataset.iloc[closest_idx]
        
        return {
            'main': {
                'temp': closest_row.get('TAVG', 20),
                'temp_max': closest_row.get('TMAX', 25),
                'temp_min': closest_row.get('TMIN', 15),
                'humidity': 60
            },
            'weather': [{
                'main': 'Clear' if closest_row.get('PRCP', 0) == 0 else 'Rain',
                'description': 'clear sky' if closest_row.get('PRCP', 0) == 0 else 'light rain'
            }],
            'rain': {'1h': closest_row.get('PRCP', 0)},
            'wind': {'speed': 5},
            'visibility': 10000
        }
    
    def _adjust_segments_for_weather(self, segments: List[RouteSegment], 
                                   weather_analysis: Dict) -> List[RouteSegment]:
        """Adjust route segments based on weather analysis."""
        adjusted_segments = []
        
        for i, segment in enumerate(segments):
            # Get weather score for this segment
            if 'segment_analyses' in weather_analysis and i < len(weather_analysis['segment_analyses']):
                weather_score = weather_analysis['segment_analyses'][i]['overall_score']
            else:
                weather_score = 0.0
            
            # Calculate traffic delay based on weather
            traffic_delay = self._calculate_traffic_delay(weather_score, segment.distance_km)
            
            # Check for charging availability
            charging_available = self._check_charging_availability(segment)
            
            # Create adjusted segment
            adjusted_segment = RouteSegment(
                start_lat=segment.start_lat,
                start_lon=segment.start_lon,
                end_lat=segment.end_lat,
                end_lon=segment.end_lon,
                distance_km=segment.distance_km,
                base_duration_minutes=segment.base_duration_minutes,
                weather_score=weather_score,
                traffic_delay_minutes=traffic_delay,
                charging_available=charging_available,
                segment_id=segment.segment_id
            )
            adjusted_segments.append(adjusted_segment)
        
        return adjusted_segments
    
    def _find_optimal_charging_stops(self, segments: List[RouteSegment], 
                                   vehicle_specs: Dict, preferences: Dict) -> List[ChargingStop]:
        """Find optimal charging stops along the route."""
        charging_stops = []
        current_range = vehicle_specs['range_km']
        total_distance = 0
        
        for i, segment in enumerate(segments):
            total_distance += segment.distance_km
            current_range -= segment.distance_km
            
            # Check if we need to charge
            if current_range < 50:  # Reserve 50km buffer
                # Find nearest charging station
                station = self._find_nearest_charging_station(
                    segment.end_lat, segment.end_lon
                )
                
                if station:
                    # Calculate charging time based on weather
                    weather_impact = 1.0 + (segment.weather_score * 0.1)
                    base_charging_time = self._calculate_base_charging_time(
                        vehicle_specs, station
                    )
                    charging_time = base_charging_time * weather_impact
                    
                    charging_stop = ChargingStop(
                        station_id=station['InfrastructureID'],
                        lat=station['Latitude'],
                        lon=station['Longitude'],
                        charging_time_minutes=charging_time,
                        weather_impact_factor=weather_impact,
                        distance_from_origin_km=total_distance,
                        station_type=station.get('RatePerHour', 'Unknown'),
                        cost_per_hour=station.get('RatePerHour', 'Free')
                    )
                    charging_stops.append(charging_stop)
                    current_range = vehicle_specs['range_km']  # Reset range after charging
        
        return charging_stops
    
    def _calculate_safety_score(self, segments: List[RouteSegment], 
                              weather_analysis: Dict) -> float:
        """Calculate overall safety score for the route (0-10, higher is safer)."""
        if not segments:
            return 5.0
        
        # Base safety score
        base_safety = 7.0
        
        # Weather impact on safety
        avg_weather_score = np.mean([seg.weather_score for seg in segments])
        weather_penalty = avg_weather_score * 0.3
        
        # Traffic impact on safety
        avg_traffic_delay = np.mean([seg.traffic_delay_minutes for seg in segments])
        traffic_penalty = min(avg_traffic_delay * 0.1, 2.0)
        
        # Calculate final safety score
        safety_score = max(0, base_safety - weather_penalty - traffic_penalty)
        return min(safety_score, 10.0)
    
    def _calculate_efficiency_score(self, segments: List[RouteSegment], 
                                  charging_stops: List[ChargingStop]) -> float:
        """Calculate efficiency score for the route (0-10, higher is more efficient)."""
        if not segments:
            return 5.0
        
        # Base efficiency score
        base_efficiency = 7.0
        
        # Weather impact on efficiency
        avg_weather_score = np.mean([seg.weather_score for seg in segments])
        weather_penalty = avg_weather_score * 0.2
        
        # Charging stop impact on efficiency
        charging_penalty = len(charging_stops) * 0.5
        
        # Calculate final efficiency score
        efficiency_score = max(0, base_efficiency - weather_penalty - charging_penalty)
        return min(efficiency_score, 10.0)
    
    def _generate_route_recommendations(self, segments: List[RouteSegment], 
                                      charging_stops: List[ChargingStop],
                                      weather_analysis: Dict, preferences: Dict) -> List[Dict]:
        """Generate route recommendations based on analysis."""
        recommendations = []
        
        # Weather-based recommendations
        if weather_analysis.get('overall_route_severity') == 'severe':
            recommendations.append({
                'type': 'weather_warning',
                'priority': 'high',
                'message': 'Severe weather conditions detected along route. Consider delaying trip.',
                'action': 'Delay departure or choose alternative route.',
                'impact': 'High'
            })
        elif weather_analysis.get('overall_route_severity') == 'high':
            recommendations.append({
                'type': 'weather_caution',
                'priority': 'medium',
                'message': 'High weather sensitivity detected. Plan for longer travel time.',
                'action': 'Allow extra time and monitor conditions.',
                'impact': 'Medium'
            })
        
        # Charging recommendations
        if len(charging_stops) > preferences.get('max_charging_stops', 3):
            recommendations.append({
                'type': 'charging_planning',
                'priority': 'medium',
                'message': f'Route requires {len(charging_stops)} charging stops, exceeding preference.',
                'action': 'Consider alternative route or plan for longer journey.',
                'impact': 'Medium'
            })
        elif charging_stops:
            recommendations.append({
                'type': 'charging_plan',
                'priority': 'low',
                'message': f'Plan for {len(charging_stops)} charging stops along route.',
                'action': 'Schedule charging stops and monitor battery levels.',
                'impact': 'Low'
            })
        
        # Safety recommendations
        avg_weather_score = np.mean([seg.weather_score for seg in segments])
        if avg_weather_score >= 6:
            recommendations.append({
                'type': 'safety_precaution',
                'priority': 'high',
                'message': 'High weather impact on safety. Reduce speed and increase following distance.',
                'action': 'Drive cautiously and be prepared for changing conditions.',
                'impact': 'High'
            })
        
        return recommendations
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers."""
        # Simple approximation for small distances
        return np.sqrt((lat2 - lat1)**2 + (lon2 - lon1)**2) * 111
    
    def _calculate_traffic_delay(self, weather_score: float, distance_km: float) -> float:
        """Calculate traffic delay based on weather score and distance."""
        # Weather impact on traffic
        weather_delay_factor = 1 + (weather_score * 0.1)
        
        # Base traffic delay (minutes per km)
        base_delay_per_km = 0.5
        
        return distance_km * base_delay_per_km * weather_delay_factor
    
    def _check_charging_availability(self, segment: RouteSegment) -> bool:
        """Check if charging is available near the segment."""
        # Find charging stations near segment midpoint
        mid_lat = (segment.start_lat + segment.end_lat) / 2
        mid_lon = (segment.start_lon + segment.end_lon) / 2
        
        # Check if there are charging stations within 5km
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                distance = self._calculate_distance(mid_lat, mid_lon, row['Latitude'], row['Longitude'])
                if distance <= 5:
                    return True
        
        return False
    
    def _find_nearest_charging_station(self, lat: float, lon: float) -> Optional[Dict]:
        """Find the nearest charging station to given coordinates."""
        if self.dataset.empty:
            return None
        
        min_distance = float('inf')
        nearest_station = None
        
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                distance = self._calculate_distance(lat, lon, row['Latitude'], row['Longitude'])
                if distance < min_distance:
                    min_distance = distance
                    nearest_station = row.to_dict()
        
        return nearest_station if min_distance <= 10 else None  # Within 10km
    
    def _calculate_base_charging_time(self, vehicle_specs: Dict, station: Dict) -> float:
        """Calculate base charging time in minutes."""
        # Simplified calculation based on vehicle specs
        battery_capacity = vehicle_specs.get('battery_capacity_kwh', 60)
        charging_speed = vehicle_specs.get('charging_speed_kw', 50)
        
        # Assume we need to charge 80% of battery
        charge_needed = battery_capacity * 0.8
        
        # Calculate time in hours, then convert to minutes
        charging_time_hours = charge_needed / charging_speed
        return charging_time_hours * 60
    
    def _get_default_weather_analysis(self) -> Dict:
        """Get default weather analysis when no data is available."""
        return {
            'overall_route_severity': 'unknown',
            'route_analysis': {
                'total_segments': 0,
                'avg_score': 0.0,
                'max_score': 0.0,
                'min_score': 0.0,
                'score_std': 0.0,
                'severe_segments': 0,
                'moderate_segments': 0,
                'low_segments': 0
            },
            'most_severe_segment': None,
            'segment_analyses': [],
            'route_recommendations': []
        }
    
    def _get_default_weather_data(self) -> Dict:
        """Get default weather data when no data is available."""
        return {
            'main': {
                'temp': 20,
                'temp_max': 25,
                'temp_min': 15,
                'humidity': 60
            },
            'weather': [{
                'main': 'Clear',
                'description': 'clear sky'
            }],
            'rain': {'1h': 0},
            'wind': {'speed': 5},
            'visibility': 10000
        }
    
    def get_route_summary(self, route_id: str) -> Optional[Dict]:
        """Get a summary of a specific route."""
        if route_id not in self.routing_cache:
            return None
        
        route = self.routing_cache[route_id]
        
        return {
            'route_id': route.route_id,
            'origin': route.origin,
            'destination': route.destination,
            'total_distance_km': route.total_distance_km,
            'total_duration_minutes': route.total_duration_minutes,
            'weather_adjusted_duration_minutes': route.weather_adjusted_duration_minutes,
            'safety_score': route.safety_score,
            'efficiency_score': route.efficiency_score,
            'charging_stops_count': len(route.charging_stops),
            'weather_severity': route.weather_analysis.get('overall_route_severity', 'unknown'),
            'recommendations_count': len(route.recommendations),
            'generated_at': route.generated_at.isoformat()
        }
    
    def get_route_history(self, limit: int = 10) -> List[Dict]:
        """Get recent route history."""
        recent_routes = self.route_history[-limit:]
        return [self.get_route_summary(route.route_id) for route in recent_routes]


def main():
    """Example usage of the Dynamic Routing Engine."""
    print("=== Dynamic Routing Engine Demo ===\n")
    
    # Initialize the routing engine
    routing_engine = DynamicRoutingEngine()
    
    # Example coordinates from the dataset
    origin = (48.4251, -123.3638)
    destination = (48.4469, -123.3351)
    
    # Vehicle specifications
    vehicle_specs = {
        'range_km': 250,
        'charging_speed_kw': 50,
        'battery_capacity_kwh': 60,
        'efficiency_wh_per_km': 200
    }
    
    # User preferences
    preferences = {
        'max_weather_tolerance': 6.0,
        'prefer_fast_charging': True,
        'avoid_tolls': False,
        'max_charging_stops': 2,
        'safety_priority': 'high'
    }
    
    print("1. Generating weather-aware route...")
    route = routing_engine.generate_weather_aware_route(
        origin, destination, vehicle_specs, preferences
    )
    
    print(f"   Route ID: {route.route_id}")
    print(f"   Distance: {route.total_distance_km:.2f} km")
    print(f"   Base Duration: {route.total_duration_minutes:.1f} minutes")
    print(f"   Weather-Adjusted Duration: {route.weather_adjusted_duration_minutes:.1f} minutes")
    print(f"   Safety Score: {route.safety_score:.1f}/10")
    print(f"   Efficiency Score: {route.efficiency_score:.1f}/10")
    print(f"   Charging Stops: {len(route.charging_stops)}")
    print(f"   Weather Severity: {route.weather_analysis.get('overall_route_severity', 'unknown')}")
    
    print(f"\n2. Route Segments:")
    for i, segment in enumerate(route.segments, 1):
        print(f"   Segment {i}: {segment.distance_km:.2f} km, "
              f"Weather Score: {segment.weather_score:.1f}, "
              f"Traffic Delay: {segment.traffic_delay_minutes:.1f} min")
    
    print(f"\n3. Charging Stops:")
    for i, stop in enumerate(route.charging_stops, 1):
        print(f"   Stop {i}: {stop.station_id} at {stop.distance_from_origin_km:.2f} km, "
              f"Charging Time: {stop.charging_time_minutes:.1f} min, "
              f"Cost: {stop.cost_per_hour}")
    
    print(f"\n4. Recommendations:")
    for i, rec in enumerate(route.recommendations, 1):
        print(f"   {i}. [{rec['priority'].upper()}] {rec['message']}")
    
    print(f"\n5. Route Summary:")
    summary = routing_engine.get_route_summary(route.route_id)
    for key, value in summary.items():
        print(f"   {key}: {value}")


if __name__ == "__main__":
    main()
