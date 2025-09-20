#!/usr/bin/env python3
"""
Weather-Aware Routing System - Complete Demonstration
Demonstrates all four use cases with the Combined_Weather_Charger_Traffic.csv dataset
"""

import sys
import os
sys.path.append('src')

from main_weather_aware_routing import WeatherAwareRoutingApp

def main():
    """Run the complete demonstration of the weather-aware routing system."""
    
    print("=" * 80)
    print("WEATHER-AWARE ROUTING SYSTEM - COMPLETE DEMONSTRATION")
    print("=" * 80)
    print()
    print("This demonstration showcases all four use cases:")
    print("1. Weather, Charger, and Traffic Data Collection via APIs")
    print("2. Weather Sensitivity Scoring Logic for EV Routes")
    print("3. Dynamic Routing Engine with Weather Adjustment")
    print("4. Real-Time Route Suggestions Integration")
    print()
    print("Using dataset: data/Combined_Weather_Charger_Traffic.csv")
    print()
    
    # Check if dataset exists
    dataset_path = "data/Combined_Weather_Charger_Traffic.csv"
    if not os.path.exists(dataset_path):
        print(f"❌ Error: Dataset not found at {dataset_path}")
        print("Please ensure the dataset file exists in the data/ directory")
        return 1
    
    try:
        # Initialize the application
        print("🚀 Initializing Weather-Aware Routing Application...")
        app = WeatherAwareRoutingApp(dataset_path)
        print("✅ Application initialized successfully!")
        print()
        
        # Run the comprehensive demonstration
        print("🎯 Running comprehensive demonstration...")
        print()
        app.demonstrate_all_use_cases()
        
        print()
        print("🎉 Demonstration completed successfully!")
        print()
        print("Key Features Demonstrated:")
        print("✅ Real-time weather data collection and analysis")
        print("✅ EV-specific weather sensitivity scoring")
        print("✅ Dynamic route generation with weather adjustments")
        print("✅ Charging station optimization")
        print("✅ Safety and efficiency scoring")
        print("✅ Real-time UI integration and suggestions")
        print("✅ Traffic and weather alert system")
        print()
        print("The system is ready for integration into mobile/web applications!")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error during demonstration: {e}")
        print("Please check the error message and ensure all dependencies are installed.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
