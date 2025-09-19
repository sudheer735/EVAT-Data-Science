"""
Main Weather-Aware Routing Application
Integrates all four use cases into a comprehensive system
"""

import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import argparse
import sys
import os

# Import our modules
from weather_aware_routing import WeatherAwareRoutingSystem
from enhanced_api_integration import EnhancedAPIIntegration
from weather_sensitivity_scoring import WeatherSensitivityScorer
from dynamic_routing_engine import DynamicRoutingEngine
from realtime_ui_integration import RealTimeUIIntegration, UIUpdate

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WeatherAwareRoutingApp:
    """
    Main application class that integrates all four use cases:
    1. Weather, Charger, and Traffic Data Collection via APIs
    2. Weather Sensitivity Scoring Logic for EV Routes
    3. Dynamic Routing Engine with Weather Adjustment
    4. Real-Time Route Suggestions Integration
    """
    
    def __init__(self, dataset_path: str = "data/Combined_Weather_Charger_Traffic.csv"):
        """Initialize the comprehensive weather-aware routing application."""
        self.dataset_path = dataset_path
        
        # Initialize all components
        logger.info("Initializing Weather-Aware Routing Application...")
        
        # Use Case 1: API Integration
        self.api_integration = EnhancedAPIIntegration(dataset_path)
        
        # Use Case 2: Weather Sensitivity Scoring
        self.weather_scorer = WeatherSensitivityScorer(dataset_path)
        
        # Use Case 3: Dynamic Routing Engine
        self.routing_engine = DynamicRoutingEngine(dataset_path)
        self.routing_engine.set_weather_scorer(self.weather_scorer)
        
        # Use Case 4: Real-Time UI Integration
        self.ui_integration = RealTimeUIIntegration(self.routing_engine, self.weather_scorer)
        
        # Legacy system for backward compatibility
        self.legacy_system = WeatherAwareRoutingSystem()
        
        logger.info("Application initialized successfully")
    
    def demonstrate_all_use_cases(self, origin: Tuple[float, float] = None, 
                                 destination: Tuple[float, float] = None):
        """
        Demonstrate all four use cases with example data.
        
        Args:
            origin: Optional origin coordinates
            destination: Optional destination coordinates
        """
        if origin is None:
            origin = (48.4251, -123.3638)  # Victoria, BC
        if destination is None:
            destination = (48.4469, -123.3351)  # Another location in Victoria
        
        print("=" * 80)
        print("WEATHER-AWARE ROUTING SYSTEM - COMPREHENSIVE DEMONSTRATION")
        print("=" * 80)
        
        # Use Case 1: Data Collection
        print("\n" + "=" * 60)
        print("USE CASE 1: WEATHER, CHARGER, AND TRAFFIC DATA COLLECTION")
        print("=" * 60)
        
        logger.info("Demonstrating Use Case 1: Data Collection")
        
        # Get dataset statistics
        stats = self.api_integration.get_dataset_statistics()
        print(f"\nDataset Statistics:")
        for category, data in stats.items():
            if isinstance(data, dict):
                print(f"  {category}:")
                for key, value in data.items():
                    print(f"    {key}: {value}")
            else:
                print(f"  {category}: {data}")
        
        # Collect comprehensive route data
        print(f"\nCollecting data for route from {origin} to {destination}:")
        route_data = self.api_integration.collect_comprehensive_route_data(origin, destination)
        
        print(f"  Weather Source: {route_data['data_sources']['weather']}")
        print(f"  Temperature: {route_data['weather_data']['main']['temp']}°C")
        print(f"  Charging Stations Found: {len(route_data['charging_stations'])}")
        print(f"  Traffic Incidents: {len(route_data['traffic_data']['incidents'])}")
        print(f"  Route Distance: {route_data['route_distance_km']:.2f} km")
        
        # Use Case 2: Weather Sensitivity Scoring
        print("\n" + "=" * 60)
        print("USE CASE 2: WEATHER SENSITIVITY SCORING LOGIC")
        print("=" * 60)
        
        logger.info("Demonstrating Use Case 2: Weather Sensitivity Scoring")
        
        # Analyze weather sensitivity for the route
        weather_analysis = self.weather_scorer.analyze_route_weather_sensitivity([
            {'lat': origin[0], 'lon': origin[1], 'weather': route_data['weather_data']},
            {'lat': destination[0], 'lon': destination[1], 'weather': route_data['weather_data']}
        ])
        
        print(f"\nWeather Sensitivity Analysis:")
        print(f"  Overall Route Severity: {weather_analysis['overall_route_severity']}")
        print(f"  Average Score: {weather_analysis['route_analysis']['avg_score']:.2f}/10")
        print(f"  Maximum Score: {weather_analysis['route_analysis']['max_score']:.2f}/10")
        print(f"  Severe Segments: {weather_analysis['route_analysis']['severe_segments']}")
        print(f"  Moderate Segments: {weather_analysis['route_analysis']['moderate_segments']}")
        print(f"  Low Segments: {weather_analysis['route_analysis']['low_segments']}")
        
        # Show detailed segment analysis
        if weather_analysis['segment_analyses']:
            print(f"\nDetailed Segment Analysis:")
            for i, segment in enumerate(weather_analysis['segment_analyses'], 1):
                print(f"  Segment {i}:")
                print(f"    Weather Score: {segment['overall_score']:.2f}/10")
                print(f"    Severity: {segment['severity_level']}")
                print(f"    Temperature: {segment['weather_conditions']['temperature_c']}°C")
                print(f"    Precipitation: {segment['weather_conditions']['precipitation_mmh']} mm/h")
        
        # Use Case 3: Dynamic Routing Engine
        print("\n" + "=" * 60)
        print("USE CASE 3: DYNAMIC ROUTING ENGINE WITH WEATHER ADJUSTMENT")
        print("=" * 60)
        
        logger.info("Demonstrating Use Case 3: Dynamic Routing Engine")
        
        # Vehicle specifications
        vehicle_specs = {
            'range_km': 300,
            'charging_speed_kw': 50,
            'battery_capacity_kwh': 60,
            'efficiency_wh_per_km': 200
        }
        
        # User preferences
        preferences = {
            'max_weather_tolerance': 6.0,
            'prefer_fast_charging': True,
            'max_charging_stops': 3,
            'safety_priority': 'high',
            'efficiency_priority': 'medium'
        }
        
        # Generate weather-aware route
        print(f"\nGenerating weather-aware route...")
        route = self.routing_engine.generate_weather_aware_route(
            origin, destination, vehicle_specs, preferences
        )
        
        print(f"  Route ID: {route.route_id}")
        print(f"  Total Distance: {route.total_distance_km:.2f} km")
        print(f"  Base Duration: {route.total_duration_minutes:.1f} minutes")
        print(f"  Weather-Adjusted Duration: {route.weather_adjusted_duration_minutes:.1f} minutes")
        print(f"  Safety Score: {route.safety_score:.1f}/10")
        print(f"  Efficiency Score: {route.efficiency_score:.1f}/10")
        print(f"  Charging Stops: {len(route.charging_stops)}")
        
        # Show route segments
        print(f"\nRoute Segments:")
        for i, segment in enumerate(route.segments, 1):
            print(f"  Segment {i}:")
            print(f"    Distance: {segment.distance_km:.2f} km")
            print(f"    Base Duration: {segment.base_duration_minutes:.1f} min")
            print(f"    Weather Score: {segment.weather_score:.2f}/10")
            print(f"    Traffic Delay: {segment.traffic_delay_minutes:.1f} min")
            print(f"    Charging Available: {segment.charging_available}")
        
        # Show charging stops
        if route.charging_stops:
            print(f"\nCharging Stops:")
            for i, stop in enumerate(route.charging_stops, 1):
                print(f"  Stop {i}:")
                print(f"    Station ID: {stop.station_id}")
                print(f"    Location: ({stop.lat:.4f}, {stop.lon:.4f})")
                print(f"    Distance from Origin: {stop.distance_from_origin_km:.2f} km")
                print(f"    Charging Time: {stop.charging_time_minutes:.1f} minutes")
                print(f"    Weather Impact Factor: {stop.weather_impact_factor:.2f}")
                print(f"    Cost: {stop.cost_per_hour}")
        
        # Show recommendations
        print(f"\nRoute Recommendations:")
        for i, rec in enumerate(route.recommendations, 1):
            print(f"  {i}. [{rec['priority'].upper()}] {rec['message']}")
            print(f"     Action: {rec['action']}")
            print(f"     Impact: {rec['impact']}")
        
        # Use Case 4: Real-Time UI Integration
        print("\n" + "=" * 60)
        print("USE CASE 4: REAL-TIME ROUTE SUGGESTIONS INTEGRATION")
        print("=" * 60)
        
        logger.info("Demonstrating Use Case 4: Real-Time UI Integration")
        
        # Generate multiple route suggestions
        print(f"\nGenerating route suggestions for UI...")
        suggestions = self.ui_integration.generate_route_suggestions(
            origin, destination, preferences, session_id="demo_session"
        )
        
        print(f"  Generated {len(suggestions)} route suggestions")
        
        for i, suggestion in enumerate(suggestions, 1):
            print(f"\n  Suggestion {i} ({suggestion.route_type}):")
            print(f"    Distance: {suggestion.total_distance_km:.2f} km")
            print(f"    Duration: {suggestion.estimated_duration_minutes:.1f} min")
            print(f"    Weather-Adjusted Duration: {suggestion.weather_adjusted_duration_minutes:.1f} min")
            print(f"    Safety Score: {suggestion.safety_score:.1f}/10")
            print(f"    Efficiency Score: {suggestion.efficiency_score:.1f}/10")
            print(f"    Confidence: {suggestion.confidence_score:.2f}")
            print(f"    Charging Stops: {len(suggestion.charging_stops)}")
            print(f"    Weather Severity: {suggestion.weather_conditions['overall_severity']}")
        
        # Demonstrate real-time updates
        print(f"\nReal-Time Updates:")
        
        # Weather alerts
        weather_alerts = self.ui_integration.check_weather_alerts(origin)
        print(f"  Weather Alerts: {len(weather_alerts)}")
        for alert in weather_alerts:
            print(f"    [{alert.priority.upper()}] {alert.message}")
        
        # Traffic alerts
        traffic_alerts = self.ui_integration.check_traffic_alerts(origin, destination)
        print(f"  Traffic Alerts: {len(traffic_alerts)}")
        for alert in traffic_alerts:
            print(f"    [{alert.priority.upper()}] {alert.message}")
        
        # Charging status
        charging_update = self.ui_integration.get_charging_status_update("demo_session", origin)
        if charging_update:
            print(f"  Charging Status: {charging_update.message}")
        
        # Clean up
        self.ui_integration.stop_session("demo_session")
        
        print("\n" + "=" * 80)
        print("DEMONSTRATION COMPLETED SUCCESSFULLY")
        print("=" * 80)
    
    def run_interactive_mode(self):
        """Run the application in interactive mode."""
        print("Weather-Aware Routing System - Interactive Mode")
        print("Type 'help' for available commands, 'quit' to exit")
        
        while True:
            try:
                command = input("\n> ").strip().lower()
                
                if command == 'quit' or command == 'exit':
                    print("Goodbye!")
                    break
                elif command == 'help':
                    self._show_help()
                elif command == 'demo':
                    self.demonstrate_all_use_cases()
                elif command.startswith('route'):
                    self._handle_route_command(command)
                elif command.startswith('weather'):
                    self._handle_weather_command(command)
                elif command == 'stats':
                    self._show_dataset_stats()
                else:
                    print("Unknown command. Type 'help' for available commands.")
                    
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    def _show_help(self):
        """Show available commands."""
        print("\nAvailable Commands:")
        print("  demo                    - Run full demonstration of all use cases")
        print("  route <origin> <dest>   - Generate route between coordinates")
        print("  weather <lat> <lon>     - Check weather at coordinates")
        print("  stats                   - Show dataset statistics")
        print("  help                    - Show this help message")
        print("  quit/exit               - Exit the application")
        print("\nExample coordinates (Victoria, BC):")
        print("  Origin: 48.4251, -123.3638")
        print("  Destination: 48.4469, -123.3351")
    
    def _handle_route_command(self, command: str):
        """Handle route generation command."""
        parts = command.split()
        if len(parts) != 3:
            print("Usage: route <origin_lat,origin_lon> <dest_lat,dest_lon>")
            print("Example: route 48.4251,-123.3638 48.4469,-123.3351")
            return
        
        try:
            origin_str, dest_str = parts[1], parts[2]
            origin = tuple(map(float, origin_str.split(',')))
            destination = tuple(map(float, dest_str.split(',')))
            
            print(f"Generating route from {origin} to {destination}...")
            
            # Generate route
            route = self.routing_engine.generate_weather_aware_route(origin, destination)
            
            print(f"Route ID: {route.route_id}")
            print(f"Distance: {route.total_distance_km:.2f} km")
            print(f"Duration: {route.weather_adjusted_duration_minutes:.1f} minutes")
            print(f"Safety Score: {route.safety_score:.1f}/10")
            print(f"Charging Stops: {len(route.charging_stops)}")
            
        except ValueError:
            print("Invalid coordinates. Use format: lat,lon")
        except Exception as e:
            print(f"Error generating route: {e}")
    
    def _handle_weather_command(self, command: str):
        """Handle weather check command."""
        parts = command.split()
        if len(parts) != 3:
            print("Usage: weather <lat> <lon>")
            print("Example: weather 48.4251 -123.3638")
            return
        
        try:
            lat, lon = float(parts[1]), float(parts[2])
            
            print(f"Checking weather at ({lat}, {lon})...")
            
            # Get weather data
            weather_data = self.api_integration.get_weather_for_location(lat, lon)
            
            # Analyze weather sensitivity
            sensitivity = self.weather_scorer.calculate_weather_sensitivity_score(weather_data)
            
            print(f"Weather Analysis:")
            print(f"  Temperature: {sensitivity['weather_conditions']['temperature_c']}°C")
            print(f"  Precipitation: {sensitivity['weather_conditions']['precipitation_mmh']} mm/h")
            print(f"  Overall Score: {sensitivity['overall_score']:.2f}/10")
            print(f"  Severity: {sensitivity['severity_level']}")
            
            if sensitivity['recommendations']:
                print(f"  Recommendations:")
                for rec in sensitivity['recommendations']:
                    print(f"    - {rec['message']}")
            
        except ValueError:
            print("Invalid coordinates. Use numeric values.")
        except Exception as e:
            print(f"Error checking weather: {e}")
    
    def _show_dataset_stats(self):
        """Show dataset statistics."""
        stats = self.api_integration.get_dataset_statistics()
        print("\nDataset Statistics:")
        for category, data in stats.items():
            if isinstance(data, dict):
                print(f"  {category}:")
                for key, value in data.items():
                    print(f"    {key}: {value}")
            else:
                print(f"  {category}: {data}")
    
    def export_route_data(self, route_id: str, output_file: str = None):
        """Export route data to JSON file."""
        if route_id not in self.routing_engine.routing_cache:
            print(f"Route {route_id} not found")
            return
        
        route = self.routing_engine.routing_cache[route_id]
        
        if output_file is None:
            output_file = f"route_{route_id}.json"
        
        # Convert route to dictionary
        route_data = {
            'route_id': route.route_id,
            'origin': route.origin,
            'destination': route.destination,
            'total_distance_km': route.total_distance_km,
            'total_duration_minutes': route.total_duration_minutes,
            'weather_adjusted_duration_minutes': route.weather_adjusted_duration_minutes,
            'safety_score': route.safety_score,
            'efficiency_score': route.efficiency_score,
            'segments': [
                {
                    'segment_id': seg.segment_id,
                    'start_lat': seg.start_lat,
                    'start_lon': seg.start_lon,
                    'end_lat': seg.end_lat,
                    'end_lon': seg.end_lon,
                    'distance_km': seg.distance_km,
                    'base_duration_minutes': seg.base_duration_minutes,
                    'weather_score': seg.weather_score,
                    'traffic_delay_minutes': seg.traffic_delay_minutes,
                    'charging_available': seg.charging_available
                }
                for seg in route.segments
            ],
            'charging_stops': [
                {
                    'station_id': stop.station_id,
                    'lat': stop.lat,
                    'lon': stop.lon,
                    'charging_time_minutes': stop.charging_time_minutes,
                    'weather_impact_factor': stop.weather_impact_factor,
                    'distance_from_origin_km': stop.distance_from_origin_km,
                    'station_type': stop.station_type,
                    'cost_per_hour': stop.cost_per_hour
                }
                for stop in route.charging_stops
            ],
            'weather_analysis': route.weather_analysis,
            'recommendations': route.recommendations,
            'generated_at': route.generated_at.isoformat()
        }
        
        with open(output_file, 'w') as f:
            json.dump(route_data, f, indent=2)
        
        print(f"Route data exported to {output_file}")


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(description='Weather-Aware Routing System')
    parser.add_argument('--dataset', default='data/Combined_Weather_Charger_Traffic.csv',
                       help='Path to the dataset file')
    parser.add_argument('--mode', choices=['demo', 'interactive'], default='demo',
                       help='Run mode: demo or interactive')
    parser.add_argument('--origin', help='Origin coordinates (lat,lon)')
    parser.add_argument('--destination', help='Destination coordinates (lat,lon)')
    parser.add_argument('--export', help='Export route data to JSON file')
    
    args = parser.parse_args()
    
    # Check if dataset exists
    if not os.path.exists(args.dataset):
        print(f"Error: Dataset file not found at {args.dataset}")
        print("Please ensure the dataset file exists or specify the correct path with --dataset")
        sys.exit(1)
    
    # Initialize the application
    try:
        app = WeatherAwareRoutingApp(args.dataset)
    except Exception as e:
        print(f"Error initializing application: {e}")
        sys.exit(1)
    
    if args.mode == 'demo':
        # Run demonstration
        origin = None
        destination = None
        
        if args.origin:
            try:
                origin = tuple(map(float, args.origin.split(',')))
            except ValueError:
                print("Invalid origin coordinates. Use format: lat,lon")
                sys.exit(1)
        
        if args.destination:
            try:
                destination = tuple(map(float, args.destination.split(',')))
            except ValueError:
                print("Invalid destination coordinates. Use format: lat,lon")
                sys.exit(1)
        
        app.demonstrate_all_use_cases(origin, destination)
        
        # Export route data if requested
        if args.export:
            # Get the most recent route
            if app.routing_engine.route_history:
                latest_route = app.routing_engine.route_history[-1]
                app.export_route_data(latest_route.route_id, args.export)
    
    elif args.mode == 'interactive':
        # Run interactive mode
        app.run_interactive_mode()


if __name__ == "__main__":
    main()
