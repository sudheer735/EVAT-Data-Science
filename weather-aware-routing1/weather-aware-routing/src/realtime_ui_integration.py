"""
Real-Time Route Suggestions Integration for App UI
Provides real-time route suggestions and updates for weather-aware EV routing
"""

import json
import asyncio
from typing import Dict, List, Tuple, Optional, Any, Callable
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass, asdict
import threading
import time

# Optional websockets import
try:
    import websockets
    WEBSOCKETS_AVAILABLE = True
except ImportError:
    WEBSOCKETS_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class UIRouteSuggestion:
    """Represents a route suggestion for the UI."""
    suggestion_id: str
    route_type: str  # 'primary', 'alternative', 'weather_optimized'
    origin: Tuple[float, float]
    destination: Tuple[float, float]
    total_distance_km: float
    estimated_duration_minutes: float
    weather_adjusted_duration_minutes: float
    safety_score: float
    efficiency_score: float
    charging_stops: List[Dict]
    weather_conditions: Dict
    recommendations: List[Dict]
    confidence_score: float
    generated_at: datetime
    expires_at: datetime

@dataclass
class UIUpdate:
    """Represents a real-time update for the UI."""
    update_type: str  # 'route_update', 'weather_alert', 'traffic_alert', 'charging_status'
    message: str
    priority: str  # 'low', 'medium', 'high', 'critical'
    data: Dict
    timestamp: datetime

class RealTimeUIIntegration:
    """
    Real-time UI integration system for weather-aware EV routing.
    Provides live updates, suggestions, and alerts to the mobile/web app.
    """
    
    def __init__(self, routing_engine=None, weather_scorer=None):
        """Initialize the real-time UI integration."""
        self.routing_engine = routing_engine
        self.weather_scorer = weather_scorer
        self.active_sessions = {}
        self.update_callbacks = []
        self.websocket_server = None
        self.is_running = False
        
    def set_routing_engine(self, routing_engine):
        """Set the routing engine."""
        self.routing_engine = routing_engine
    
    def set_weather_scorer(self, weather_scorer):
        """Set the weather scorer."""
        self.weather_scorer = weather_scorer
    
    def add_update_callback(self, callback: Callable[[UIUpdate], None]):
        """Add a callback for UI updates."""
        self.update_callbacks.append(callback)
    
    def remove_update_callback(self, callback: Callable[[UIUpdate], None]):
        """Remove a callback for UI updates."""
        if callback in self.update_callbacks:
            self.update_callbacks.remove(callback)
    
    def _notify_ui_update(self, update: UIUpdate):
        """Notify all registered callbacks of a UI update."""
        for callback in self.update_callbacks:
            try:
                callback(update)
            except Exception as e:
                logger.error(f"Error in UI update callback: {e}")
    
    def generate_route_suggestions(self, origin: Tuple[float, float], 
                                 destination: Tuple[float, float],
                                 user_preferences: Dict = None,
                                 session_id: str = None) -> List[UIRouteSuggestion]:
        """
        Generate multiple route suggestions for the UI.
        
        Args:
            origin: (latitude, longitude) of origin
            destination: (latitude, longitude) of destination
            user_preferences: User preferences for routing
            session_id: Optional session ID for tracking
            
        Returns:
            List of route suggestions for the UI
        """
        if not self.routing_engine:
            logger.error("Routing engine not set")
            return []
        
        if user_preferences is None:
            user_preferences = {
                'max_weather_tolerance': 6.0,
                'prefer_fast_charging': True,
                'max_charging_stops': 3,
                'safety_priority': 'high',
                'efficiency_priority': 'medium'
            }
        
        suggestions = []
        
        # Generate primary route
        primary_route = self.routing_engine.generate_weather_aware_route(
            origin, destination, preferences=user_preferences
        )
        
        primary_suggestion = self._convert_route_to_ui_suggestion(
            primary_route, 'primary', user_preferences
        )
        suggestions.append(primary_suggestion)
        
        # Generate alternative routes with different preferences
        alternative_preferences = [
            {**user_preferences, 'safety_priority': 'low', 'efficiency_priority': 'high'},
            {**user_preferences, 'max_charging_stops': 1, 'prefer_fast_charging': False},
            {**user_preferences, 'max_weather_tolerance': 8.0, 'safety_priority': 'medium'}
        ]
        
        for i, alt_prefs in enumerate(alternative_preferences):
            try:
                alt_route = self.routing_engine.generate_weather_aware_route(
                    origin, destination, preferences=alt_prefs
                )
                
                alt_suggestion = self._convert_route_to_ui_suggestion(
                    alt_route, f'alternative_{i+1}', alt_prefs
                )
                suggestions.append(alt_suggestion)
            except Exception as e:
                logger.warning(f"Failed to generate alternative route {i+1}: {e}")
        
        # Store suggestions for session
        if session_id:
            self.active_sessions[session_id] = {
                'suggestions': suggestions,
                'origin': origin,
                'destination': destination,
                'preferences': user_preferences,
                'last_updated': datetime.now()
            }
        
        return suggestions
    
    def _convert_route_to_ui_suggestion(self, route, route_type: str, 
                                      preferences: Dict) -> UIRouteSuggestion:
        """Convert a route recommendation to a UI suggestion."""
        # Calculate confidence score based on various factors
        confidence_score = self._calculate_confidence_score(route, preferences)
        
        # Calculate expiration time (suggestions expire after 30 minutes)
        expires_at = datetime.now() + timedelta(minutes=30)
        
        # Convert charging stops to UI format
        ui_charging_stops = []
        for stop in route.charging_stops:
            ui_charging_stops.append({
                'station_id': stop.station_id,
                'lat': stop.lat,
                'lon': stop.lon,
                'charging_time_minutes': stop.charging_time_minutes,
                'distance_from_origin_km': stop.distance_from_origin_km,
                'station_type': stop.station_type,
                'cost_per_hour': stop.cost_per_hour,
                'weather_impact_factor': stop.weather_impact_factor
            })
        
        # Convert weather conditions to UI format
        weather_conditions = {
            'overall_severity': route.weather_analysis.get('overall_route_severity', 'unknown'),
            'avg_score': route.weather_analysis.get('route_analysis', {}).get('avg_score', 0),
            'max_score': route.weather_analysis.get('route_analysis', {}).get('max_score', 0),
            'severe_segments': route.weather_analysis.get('route_analysis', {}).get('severe_segments', 0)
        }
        
        return UIRouteSuggestion(
            suggestion_id=f"{route.route_id}_{route_type}",
            route_type=route_type,
            origin=route.origin,
            destination=route.destination,
            total_distance_km=route.total_distance_km,
            estimated_duration_minutes=route.total_duration_minutes,
            weather_adjusted_duration_minutes=route.weather_adjusted_duration_minutes,
            safety_score=route.safety_score,
            efficiency_score=route.efficiency_score,
            charging_stops=ui_charging_stops,
            weather_conditions=weather_conditions,
            recommendations=route.recommendations,
            confidence_score=confidence_score,
            generated_at=route.generated_at,
            expires_at=expires_at
        )
    
    def _calculate_confidence_score(self, route, preferences: Dict) -> float:
        """Calculate confidence score for a route suggestion (0-1)."""
        base_confidence = 0.7
        
        # Weather confidence
        weather_severity = route.weather_analysis.get('overall_route_severity', 'unknown')
        if weather_severity == 'minimal':
            weather_confidence = 0.9
        elif weather_severity == 'low':
            weather_confidence = 0.8
        elif weather_severity == 'moderate':
            weather_confidence = 0.6
        elif weather_severity == 'high':
            weather_confidence = 0.4
        elif weather_severity == 'severe':
            weather_confidence = 0.2
        else:
            weather_confidence = 0.5
        
        # Safety confidence
        safety_confidence = route.safety_score / 10.0
        
        # Efficiency confidence
        efficiency_confidence = route.efficiency_score / 10.0
        
        # Charging stops confidence
        max_charging_stops = preferences.get('max_charging_stops', 3)
        charging_confidence = max(0.3, 1.0 - (len(route.charging_stops) - max_charging_stops) * 0.2)
        
        # Calculate weighted average
        confidence = (
            base_confidence * 0.2 +
            weather_confidence * 0.3 +
            safety_confidence * 0.25 +
            efficiency_confidence * 0.15 +
            charging_confidence * 0.1
        )
        
        return min(max(confidence, 0.0), 1.0)
    
    def update_route_with_current_location(self, session_id: str, 
                                         current_location: Tuple[float, float],
                                         battery_level_percent: float = None) -> Optional[UIUpdate]:
        """
        Update route suggestions based on current location.
        
        Args:
            session_id: Session ID to update
            current_location: Current vehicle location
            battery_level_percent: Current battery level (0-100)
            
        Returns:
            UI update with new information
        """
        if session_id not in self.active_sessions:
            logger.warning(f"Session {session_id} not found")
            return None
        
        session = self.active_sessions[session_id]
        
        # Check if we need to update the route
        time_since_update = datetime.now() - session['last_updated']
        if time_since_update < timedelta(minutes=5):
            # Too soon for update
            return None
        
        # Generate updated suggestions
        try:
            updated_suggestions = self.generate_route_suggestions(
                current_location,  # Use current location as new origin
                session['destination'],
                session['preferences'],
                session_id
            )
            
            # Create update
            update = UIUpdate(
                update_type='route_update',
                message=f'Route updated based on current location. {len(updated_suggestions)} suggestions available.',
                priority='medium',
                data={
                    'session_id': session_id,
                    'current_location': current_location,
                    'battery_level_percent': battery_level_percent,
                    'suggestions_count': len(updated_suggestions),
                    'updated_at': datetime.now().isoformat()
                },
                timestamp=datetime.now()
            )
            
            # Notify UI
            self._notify_ui_update(update)
            
            return update
            
        except Exception as e:
            logger.error(f"Error updating route for session {session_id}: {e}")
            return None
    
    def check_weather_alerts(self, location: Tuple[float, float]) -> List[UIUpdate]:
        """
        Check for weather alerts at the given location.
        
        Args:
            location: (latitude, longitude) to check
            
        Returns:
            List of weather alert updates
        """
        if not self.weather_scorer:
            return []
        
        # Get weather data for location
        weather_data = self._get_weather_for_location(location)
        
        # Calculate weather sensitivity
        sensitivity_analysis = self.weather_scorer.calculate_weather_sensitivity_score(weather_data)
        
        alerts = []
        
        # Check for severe weather
        if sensitivity_analysis['severity_level'] == 'severe':
            alert = UIUpdate(
                update_type='weather_alert',
                message=f'Severe weather conditions detected: {sensitivity_analysis["weather_conditions"]["weather_description"]}',
                priority='critical',
                data={
                    'location': location,
                    'weather_score': sensitivity_analysis['overall_score'],
                    'severity': sensitivity_analysis['severity_level'],
                    'recommendations': sensitivity_analysis['recommendations']
                },
                timestamp=datetime.now()
            )
            alerts.append(alert)
        
        # Check for high weather sensitivity
        elif sensitivity_analysis['severity_level'] == 'high':
            alert = UIUpdate(
                update_type='weather_alert',
                message=f'High weather sensitivity detected: {sensitivity_analysis["weather_conditions"]["weather_description"]}',
                priority='high',
                data={
                    'location': location,
                    'weather_score': sensitivity_analysis['overall_score'],
                    'severity': sensitivity_analysis['severity_level'],
                    'recommendations': sensitivity_analysis['recommendations']
                },
                timestamp=datetime.now()
            )
            alerts.append(alert)
        
        return alerts
    
    def check_traffic_alerts(self, origin: Tuple[float, float], 
                           destination: Tuple[float, float]) -> List[UIUpdate]:
        """
        Check for traffic alerts along the route.
        
        Args:
            origin: Route origin
            destination: Route destination
            
        Returns:
            List of traffic alert updates
        """
        # This would typically integrate with a traffic API
        # For now, we'll simulate traffic alerts based on the dataset
        
        alerts = []
        
        # Simulate traffic incident detection
        if self._simulate_traffic_incident():
            alert = UIUpdate(
                update_type='traffic_alert',
                message='Traffic incident detected along route. Consider alternative route.',
                priority='medium',
                data={
                    'origin': origin,
                    'destination': destination,
                    'incident_type': 'accident',
                    'estimated_delay_minutes': 15,
                    'alternative_available': True
                },
                timestamp=datetime.now()
            )
            alerts.append(alert)
        
        return alerts
    
    def get_charging_status_update(self, session_id: str, 
                                 current_location: Tuple[float, float]) -> Optional[UIUpdate]:
        """
        Get charging status update for current location.
        
        Args:
            session_id: Session ID
            current_location: Current vehicle location
            
        Returns:
            Charging status update
        """
        if session_id not in self.active_sessions:
            return None
        
        # Find nearest charging station
        nearest_station = self._find_nearest_charging_station(current_location)
        
        if not nearest_station:
            return UIUpdate(
                update_type='charging_status',
                message='No charging stations found nearby. Plan charging stop soon.',
                priority='high',
                data={
                    'location': current_location,
                    'nearest_station': None,
                    'charging_needed': True
                },
                timestamp=datetime.now()
            )
        
        # Calculate distance to nearest station
        distance = self._calculate_distance(
            current_location[0], current_location[1],
            nearest_station['Latitude'], nearest_station['Longitude']
        )
        
        return UIUpdate(
            update_type='charging_status',
            message=f'Nearest charging station: {nearest_station.get("InfrastructureID", "Unknown")} ({distance:.1f} km away)',
            priority='low',
            data={
                'location': current_location,
                'nearest_station': {
                    'id': nearest_station.get('InfrastructureID'),
                    'lat': nearest_station['Latitude'],
                    'lon': nearest_station['Longitude'],
                    'distance_km': distance,
                    'rate_per_hour': nearest_station.get('RatePerHour', 'Unknown')
                },
                'charging_needed': distance > 20  # Need charging if more than 20km away
            },
            timestamp=datetime.now()
        )
    
    def start_real_time_monitoring(self, session_id: str, 
                                 monitoring_interval_seconds: int = 60):
        """
        Start real-time monitoring for a session.
        
        Args:
            session_id: Session ID to monitor
            monitoring_interval_seconds: Interval between checks
        """
        if session_id not in self.active_sessions:
            logger.error(f"Session {session_id} not found")
            return
        
        def monitor_loop():
            while session_id in self.active_sessions:
                try:
                    session = self.active_sessions[session_id]
                    
                    # Check weather alerts
                    weather_alerts = self.check_weather_alerts(session['origin'])
                    for alert in weather_alerts:
                        self._notify_ui_update(alert)
                    
                    # Check traffic alerts
                    traffic_alerts = self.check_traffic_alerts(
                        session['origin'], session['destination']
                    )
                    for alert in traffic_alerts:
                        self._notify_ui_update(alert)
                    
                    # Check charging status
                    charging_update = self.get_charging_status_update(
                        session_id, session['origin']
                    )
                    if charging_update:
                        self._notify_ui_update(charging_update)
                    
                    time.sleep(monitoring_interval_seconds)
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop for session {session_id}: {e}")
                    time.sleep(monitoring_interval_seconds)
        
        # Start monitoring in a separate thread
        monitoring_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitoring_thread.start()
        
        logger.info(f"Started real-time monitoring for session {session_id}")
    
    def stop_session(self, session_id: str):
        """Stop monitoring for a session."""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            logger.info(f"Stopped monitoring for session {session_id}")
    
    def get_session_suggestions(self, session_id: str) -> Optional[List[UIRouteSuggestion]]:
        """Get current suggestions for a session."""
        if session_id not in self.active_sessions:
            return None
        
        session = self.active_sessions[session_id]
        return session.get('suggestions', [])
    
    def _get_weather_for_location(self, location: Tuple[float, float]) -> Dict:
        """Get weather data for a location (simplified)."""
        # This would typically call the weather API
        # For now, return mock data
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
    
    def _simulate_traffic_incident(self) -> bool:
        """Simulate traffic incident detection (for demo purposes)."""
        import random
        return random.random() < 0.1  # 10% chance of incident
    
    def _find_nearest_charging_station(self, location: Tuple[float, float]) -> Optional[Dict]:
        """Find nearest charging station (simplified)."""
        # This would typically search a database or API
        # For now, return mock data
        return {
            'InfrastructureID': 'MOCK_STATION_001',
            'Latitude': location[0] + 0.01,
            'Longitude': location[1] + 0.01,
            'RatePerHour': 'Free'
        }
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers."""
        import math
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c


def main():
    """Example usage of the Real-Time UI Integration."""
    print("=== Real-Time UI Integration Demo ===\n")
    
    # Initialize the UI integration
    ui_integration = RealTimeUIIntegration()
    
    # Example coordinates
    origin = (48.4251, -123.3638)
    destination = (48.4469, -123.3351)
    
    # User preferences
    preferences = {
        'max_weather_tolerance': 6.0,
        'prefer_fast_charging': True,
        'max_charging_stops': 2,
        'safety_priority': 'high'
    }
    
    print("1. Generating route suggestions...")
    suggestions = ui_integration.generate_route_suggestions(
        origin, destination, preferences, session_id="demo_session"
    )
    
    print(f"   Generated {len(suggestions)} route suggestions")
    
    for i, suggestion in enumerate(suggestions, 1):
        print(f"\n   Suggestion {i} ({suggestion.route_type}):")
        print(f"     Distance: {suggestion.total_distance_km:.2f} km")
        print(f"     Duration: {suggestion.estimated_duration_minutes:.1f} min")
        print(f"     Weather-Adjusted Duration: {suggestion.weather_adjusted_duration_minutes:.1f} min")
        print(f"     Safety Score: {suggestion.safety_score:.1f}/10")
        print(f"     Efficiency Score: {suggestion.efficiency_score:.1f}/10")
        print(f"     Confidence: {suggestion.confidence_score:.2f}")
        print(f"     Charging Stops: {len(suggestion.charging_stops)}")
    
    print(f"\n2. Checking weather alerts...")
    weather_alerts = ui_integration.check_weather_alerts(origin)
    print(f"   Found {len(weather_alerts)} weather alerts")
    
    for alert in weather_alerts:
        print(f"     [{alert.priority.upper()}] {alert.message}")
    
    print(f"\n3. Checking traffic alerts...")
    traffic_alerts = ui_integration.check_traffic_alerts(origin, destination)
    print(f"   Found {len(traffic_alerts)} traffic alerts")
    
    for alert in traffic_alerts:
        print(f"     [{alert.priority.upper()}] {alert.message}")
    
    print(f"\n4. Getting charging status...")
    charging_update = ui_integration.get_charging_status_update("demo_session", origin)
    if charging_update:
        print(f"     {charging_update.message}")
        print(f"     Data: {charging_update.data}")
    
    print(f"\n5. Session management:")
    session_suggestions = ui_integration.get_session_suggestions("demo_session")
    print(f"   Session has {len(session_suggestions) if session_suggestions else 0} suggestions")
    
    # Clean up
    ui_integration.stop_session("demo_session")
    print(f"   Session stopped")


if __name__ == "__main__":
    main()
