"""
Weather-Aware Routing System - Streamlit Web UI
A comprehensive web interface for weather-aware electric vehicle routing
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
import json
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import time

# Add src directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import our modules
try:
    from weather_aware_routing import WeatherAwareRoutingSystem
    from enhanced_api_integration import EnhancedAPIIntegration
    from weather_sensitivity_scoring import WeatherSensitivityScorer
    from dynamic_routing_engine import DynamicRoutingEngine
    from realtime_ui_integration import RealTimeUIIntegration, UIUpdate
except ImportError as e:
    st.error(f"Error importing modules: {e}")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Weather-Aware EV Routing",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .route-card {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    .weather-alert {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .alert-high {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
    }
    .alert-medium {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
    }
    .alert-low {
        background-color: #e8f5e8;
        border-left: 4px solid #4caf50;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def initialize_system():
    """Initialize the weather-aware routing system with caching."""
    try:
        dataset_path = "data/Combined_Weather_Charger_Traffic.csv"
        if not os.path.exists(dataset_path):
            dataset_path = "weather_aware_routing_final/data/Combined_Weather_Charger_Traffic.csv"
        
        # Initialize all components
        api_integration = EnhancedAPIIntegration(dataset_path)
        weather_scorer = WeatherSensitivityScorer(dataset_path)
        routing_engine = DynamicRoutingEngine(dataset_path)
        routing_engine.set_weather_scorer(weather_scorer)
        ui_integration = RealTimeUIIntegration(routing_engine, weather_scorer)
        legacy_system = WeatherAwareRoutingSystem()
        
        return {
            'api_integration': api_integration,
            'weather_scorer': weather_scorer,
            'routing_engine': routing_engine,
            'ui_integration': ui_integration,
            'legacy_system': legacy_system
        }
    except Exception as e:
        st.error(f"Error initializing system: {e}")
        return None

def create_route_map(route_data, charging_stops=None):
    """Create an interactive map showing the route and charging stops."""
    if not route_data or 'route' not in route_data:
        return None
    
    # Get route coordinates
    coordinates = route_data['route'].get('coordinates', [])
    if not coordinates:
        return None
    
    # Create map centered on the route
    center_lat = sum(coord[1] for coord in coordinates) / len(coordinates)
    center_lon = sum(coord[0] for coord in coordinates) / len(coordinates)
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=10,
        tiles='OpenStreetMap'
    )
    
    # Add route line
    if len(coordinates) > 1:
        folium.PolyLine(
            locations=[[coord[1], coord[0]] for coord in coordinates],
            color='blue',
            weight=3,
            opacity=0.8,
            popup="Route"
        ).add_to(m)
    
    # Add origin and destination markers
    if coordinates:
        folium.Marker(
            location=[coordinates[0][1], coordinates[0][0]],
            popup="Origin",
            icon=folium.Icon(color='green', icon='play')
        ).add_to(m)
        
        folium.Marker(
            location=[coordinates[-1][1], coordinates[-1][0]],
            popup="Destination",
            icon=folium.Icon(color='red', icon='stop')
        ).add_to(m)
    
    # Add charging stops
    if charging_stops:
        for i, stop in enumerate(charging_stops):
            folium.Marker(
                location=[stop.get('lat', 0), stop.get('lon', 0)],
                popup=f"Charging Stop {i+1}",
                icon=folium.Icon(color='orange', icon='flash')
            ).add_to(m)
    
    return m

def display_weather_analysis(weather_data):
    """Display weather analysis in a user-friendly format."""
    if not weather_data:
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        temp = weather_data.get('main', {}).get('temp', 0)
        st.metric("Temperature", f"{temp:.1f}°C")
    
    with col2:
        humidity = weather_data.get('main', {}).get('humidity', 0)
        st.metric("Humidity", f"{humidity}%")
    
    with col3:
        wind_speed = weather_data.get('wind', {}).get('speed', 0)
        st.metric("Wind Speed", f"{wind_speed} m/s")
    
    with col4:
        precipitation = weather_data.get('rain', {}).get('1h', 0)
        st.metric("Precipitation", f"{precipitation} mm/h")

def display_route_recommendations(route):
    """Display route recommendations in cards."""
    if not route:
        return
    
    st.subheader("Route Recommendations")
    
    # Route overview
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Distance", f"{route.total_distance_km:.2f} km")
    
    with col2:
        st.metric("Duration", f"{route.weather_adjusted_duration_minutes:.1f} min")
    
    with col3:
        st.metric("Safety Score", f"{route.safety_score:.1f}/10")
    
    with col4:
        st.metric("Charging Stops", len(route.charging_stops))
    
    # Route segments
    if hasattr(route, 'segments') and route.segments:
        st.subheader("Route Segments")
        
        for i, segment in enumerate(route.segments):
            with st.expander(f"Segment {i+1}"):
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.write(f"**Distance:** {segment.distance_km:.2f} km")
                
                with col2:
                    st.write(f"**Duration:** {segment.base_duration_minutes:.1f} min")
                
                with col3:
                    st.write(f"**Weather Score:** {segment.weather_score:.2f}/10")
                
                with col4:
                    st.write(f"**Charging:** {'Yes' if segment.charging_available else 'No'}")
    
    # Charging stops
    if hasattr(route, 'charging_stops') and route.charging_stops:
        st.subheader("Charging Stops")
        
        for i, stop in enumerate(route.charging_stops):
            with st.expander(f"Charging Stop {i+1}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Station ID:** {stop.station_id}")
                    st.write(f"**Location:** ({stop.lat:.4f}, {stop.lon:.4f})")
                    st.write(f"**Distance from Origin:** {stop.distance_from_origin_km:.2f} km")
                
                with col2:
                    st.write(f"**Charging Time:** {stop.charging_time_minutes:.1f} minutes")
                    st.write(f"**Weather Impact:** {stop.weather_impact_factor:.2f}")
                    st.write(f"**Cost:** {stop.cost_per_hour}")

def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<h1 class="main-header">🌦️ Weather-Aware EV Routing System</h1>', unsafe_allow_html=True)
    
    # Initialize system
    with st.spinner("Initializing weather-aware routing system..."):
        system = initialize_system()
    
    if not system:
        st.error("Failed to initialize the system. Please check your configuration.")
        return
    
    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["Route Planning", "Weather Analysis", "Charging Stations", "System Status", "About"]
    )
    
    # Route Planning Page
    if page == "Route Planning":
        st.header("🚗 Route Planning")
        
        # Input form
        with st.form("route_form"):
            st.subheader("Enter Route Details")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Origin**")
                origin_lat = st.number_input("Latitude", value=48.4251, format="%.6f", key="origin_lat")
                origin_lon = st.number_input("Longitude", value=-123.3638, format="%.6f", key="origin_lon")
            
            with col2:
                st.write("**Destination**")
                dest_lat = st.number_input("Latitude", value=48.4469, format="%.6f", key="dest_lat")
                dest_lon = st.number_input("Longitude", value=-123.3351, format="%.6f", key="dest_lon")
            
            st.subheader("Vehicle Specifications")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                range_km = st.number_input("Range (km)", value=300, min_value=50, max_value=1000)
            
            with col2:
                charging_speed = st.number_input("Charging Speed (kW)", value=50, min_value=10, max_value=350)
            
            with col3:
                battery_capacity = st.number_input("Battery Capacity (kWh)", value=60, min_value=20, max_value=200)
            
            with col4:
                efficiency = st.number_input("Efficiency (Wh/km)", value=200, min_value=100, max_value=500)
            
            st.subheader("Preferences")
            
            col1, col2 = st.columns(2)
            
            with col1:
                max_weather_tolerance = st.slider("Max Weather Tolerance", 1.0, 10.0, 6.0, 0.1)
                prefer_fast_charging = st.checkbox("Prefer Fast Charging", value=True)
            
            with col2:
                max_charging_stops = st.number_input("Max Charging Stops", value=3, min_value=0, max_value=10)
                safety_priority = st.selectbox("Safety Priority", ["low", "medium", "high"], index=2)
            
            submitted = st.form_submit_button("Plan Route", type="primary")
        
        if submitted:
            with st.spinner("Generating weather-aware route..."):
                try:
                    # Prepare vehicle specs and preferences
                    vehicle_specs = {
                        'range_km': range_km,
                        'charging_speed_kw': charging_speed,
                        'battery_capacity_kwh': battery_capacity,
                        'efficiency_wh_per_km': efficiency
                    }
                    
                    preferences = {
                        'max_weather_tolerance': max_weather_tolerance,
                        'prefer_fast_charging': prefer_fast_charging,
                        'max_charging_stops': max_charging_stops,
                        'safety_priority': safety_priority
                    }
                    
                    # Generate route
                    origin = (origin_lat, origin_lon)
                    destination = (dest_lat, dest_lon)
                    
                    route = system['routing_engine'].generate_weather_aware_route(
                        origin, destination, vehicle_specs, preferences
                    )
                    
                    # Store in session state
                    st.session_state['current_route'] = route
                    st.session_state['route_origin'] = origin
                    st.session_state['route_destination'] = destination
                    
                    st.success("Route generated successfully!")
                    
                except Exception as e:
                    st.error(f"Error generating route: {e}")
        
        # Display route if available
        if 'current_route' in st.session_state:
            route = st.session_state['current_route']
            
            # Route map
            st.subheader("Route Map")
            
            # Get route data for mapping
            try:
                route_data = system['api_integration'].collect_comprehensive_route_data(
                    st.session_state['route_origin'], 
                    st.session_state['route_destination']
                )
                
                # Create map
                charging_stops = [{
                    'lat': stop.lat,
                    'lon': stop.lon,
                    'station_id': stop.station_id
                } for stop in route.charging_stops] if hasattr(route, 'charging_stops') else []
                
                route_map = create_route_map(route_data, charging_stops)
                
                if route_map:
                    st_folium(route_map, width=700, height=500)
                else:
                    st.info("Map data not available for this route.")
                    
            except Exception as e:
                st.warning(f"Could not generate map: {e}")
            
            # Route details
            display_route_recommendations(route)
    
    # Weather Analysis Page
    elif page == "Weather Analysis":
        st.header("🌤️ Weather Analysis")
        
        # Location input
        col1, col2 = st.columns(2)
        
        with col1:
            weather_lat = st.number_input("Latitude", value=48.4251, format="%.6f", key="weather_lat")
        
        with col2:
            weather_lon = st.number_input("Longitude", value=-123.3638, format="%.6f", key="weather_lon")
        
        if st.button("Get Weather Analysis"):
            with st.spinner("Analyzing weather conditions..."):
                try:
                    # Get weather data
                    weather_data = system['api_integration'].get_weather_for_location(weather_lat, weather_lon)
                    
                    if weather_data:
                        st.subheader("Current Weather Conditions")
                        display_weather_analysis(weather_data)
                        
                        # Weather sensitivity analysis
                        sensitivity = system['weather_scorer'].calculate_weather_sensitivity_score(weather_data)
                        
                        st.subheader("Weather Sensitivity Analysis")
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric("Overall Score", f"{sensitivity['overall_score']:.2f}/10")
                        
                        with col2:
                            severity = sensitivity['severity_level']
                            st.metric("Severity Level", severity)
                        
                        with col3:
                            temp = sensitivity['weather_conditions']['temperature_c']
                            st.metric("Temperature", f"{temp:.1f}°C")
                        
                        # Weather recommendations
                        if sensitivity.get('recommendations'):
                            st.subheader("Recommendations")
                            for rec in sensitivity['recommendations']:
                                priority = rec.get('priority', 'medium')
                                alert_class = f"alert-{priority}"
                                st.markdown(f'<div class="weather-alert {alert_class}"><strong>{rec["message"]}</strong><br>{rec.get("action", "")}</div>', unsafe_allow_html=True)
                        
                        # Weather sensitivity chart
                        st.subheader("Weather Sensitivity Breakdown")
                        
                        sensitivity_data = {
                            'Factor': ['Temperature', 'Precipitation', 'Wind', 'Visibility', 'Overall'],
                            'Score': [
                                sensitivity['weather_conditions']['temperature_c'] / 10,
                                sensitivity['weather_conditions']['precipitation_mmh'] / 10,
                                sensitivity['weather_conditions']['wind_speed_ms'] / 10,
                                sensitivity['weather_conditions']['visibility_km'] / 10,
                                sensitivity['overall_score'] / 10
                            ]
                        }
                        
                        fig = px.bar(
                            sensitivity_data, 
                            x='Factor', 
                            y='Score',
                            title="Weather Sensitivity Scores",
                            color='Score',
                            color_continuous_scale='RdYlGn_r'
                        )
                        fig.update_layout(yaxis_title="Score (0-1)", xaxis_title="Weather Factor")
                        st.plotly_chart(fig, use_container_width=True)
                    
                    else:
                        st.error("Could not retrieve weather data for the specified location.")
                
                except Exception as e:
                    st.error(f"Error analyzing weather: {e}")
    
    # Charging Stations Page
    elif page == "Charging Stations":
        st.header("🔌 Charging Stations")
        
        # Get charging station data
        try:
            # Load charging station data
            dataset_path = "data/Combined_Weather_Charger_Traffic.csv"
            if not os.path.exists(dataset_path):
                dataset_path = "weather_aware_routing_final/data/Combined_Weather_Charger_Traffic.csv"
            
            df = pd.read_csv(dataset_path)
            
            # Filter for charging station data
            if 'station_id' in df.columns:
                charging_stations = df[df['station_id'].notna()].copy()
                
                st.subheader("Charging Station Statistics")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Stations", len(charging_stations))
                
                with col2:
                    if 'station_type' in charging_stations.columns:
                        fast_charging = charging_stations[charging_stations['station_type'].str.contains('fast', case=False, na=False)]
                        st.metric("Fast Charging", len(fast_charging))
                    else:
                        st.metric("Fast Charging", "N/A")
                
                with col3:
                    if 'cost_per_hour' in charging_stations.columns:
                        avg_cost = charging_stations['cost_per_hour'].mean()
                        st.metric("Avg Cost/Hour", f"${avg_cost:.2f}")
                    else:
                        st.metric("Avg Cost/Hour", "N/A")
                
                with col4:
                    if 'lat' in charging_stations.columns and 'lon' in charging_stations.columns:
                        st.metric("Coverage Area", "Active")
                    else:
                        st.metric("Coverage Area", "N/A")
                
                # Charging station map
                if 'lat' in charging_stations.columns and 'lon' in charging_stations.columns:
                    st.subheader("Charging Station Map")
                    
                    # Create map
                    center_lat = charging_stations['lat'].mean()
                    center_lon = charging_stations['lon'].mean()
                    
                    m = folium.Map(
                        location=[center_lat, center_lon],
                        zoom_start=10,
                        tiles='OpenStreetMap'
                    )
                    
                    # Add charging stations
                    for idx, station in charging_stations.iterrows():
                        if pd.notna(station['lat']) and pd.notna(station['lon']):
                            folium.Marker(
                                location=[station['lat'], station['lon']],
                                popup=f"Station: {station.get('station_id', 'Unknown')}",
                                icon=folium.Icon(color='orange', icon='flash')
                            ).add_to(m)
                    
                    st_folium(m, width=700, height=500)
                
                # Charging station data table
                st.subheader("Charging Station Data")
                
                # Filter options
                col1, col2 = st.columns(2)
                
                with col1:
                    show_fast_only = st.checkbox("Show Fast Charging Only")
                
                with col2:
                    max_cost = st.number_input("Max Cost per Hour", value=10.0, min_value=0.0)
                
                # Apply filters
                filtered_stations = charging_stations.copy()
                
                if show_fast_only and 'station_type' in filtered_stations.columns:
                    filtered_stations = filtered_stations[filtered_stations['station_type'].str.contains('fast', case=False, na=False)]
                
                if 'cost_per_hour' in filtered_stations.columns:
                    filtered_stations = filtered_stations[filtered_stations['cost_per_hour'] <= max_cost]
                
                # Display table
                display_columns = ['station_id', 'lat', 'lon']
                if 'station_type' in filtered_stations.columns:
                    display_columns.append('station_type')
                if 'cost_per_hour' in filtered_stations.columns:
                    display_columns.append('cost_per_hour')
                
                available_columns = [col for col in display_columns if col in filtered_stations.columns]
                
                if available_columns:
                    st.dataframe(
                        filtered_stations[available_columns].head(100),
                        use_container_width=True
                    )
                else:
                    st.info("No charging station data available for display.")
            
            else:
                st.info("No charging station data found in the dataset.")
        
        except Exception as e:
            st.error(f"Error loading charging station data: {e}")
    
    # System Status Page
    elif page == "System Status":
        st.header("📊 System Status")
        
        # System health check
        st.subheader("System Health")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            try:
                stats = system['api_integration'].get_dataset_statistics()
                st.metric("Dataset Status", "✅ Connected")
            except:
                st.metric("Dataset Status", "❌ Error")
        
        with col2:
            try:
                # Test weather scorer
                test_weather = {'main': {'temp': 20}, 'rain': {'1h': 0}, 'wind': {'speed': 5}}
                system['weather_scorer'].calculate_weather_sensitivity_score(test_weather)
                st.metric("Weather Scorer", "✅ Active")
            except:
                st.metric("Weather Scorer", "❌ Error")
        
        with col3:
            try:
                # Test routing engine
                test_origin = (48.4251, -123.3638)
                test_dest = (48.4469, -123.3351)
                system['routing_engine'].generate_weather_aware_route(test_origin, test_dest)
                st.metric("Routing Engine", "✅ Active")
            except:
                st.metric("Routing Engine", "❌ Error")
        
        # Dataset statistics
        try:
            stats = system['api_integration'].get_dataset_statistics()
            
            st.subheader("Dataset Statistics")
            
            for category, data in stats.items():
                if isinstance(data, dict):
                    st.write(f"**{category}:**")
                    for key, value in data.items():
                        st.write(f"  - {key}: {value}")
                else:
                    st.write(f"**{category}:** {data}")
        
        except Exception as e:
            st.error(f"Error retrieving dataset statistics: {e}")
        
        # Recent routes
        if hasattr(system['routing_engine'], 'route_history') and system['routing_engine'].route_history:
            st.subheader("Recent Routes")
            
            for i, route in enumerate(system['routing_engine'].route_history[-5:]):
                with st.expander(f"Route {i+1} - {route.route_id}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write(f"**Distance:** {route.total_distance_km:.2f} km")
                    
                    with col2:
                        st.write(f"**Duration:** {route.weather_adjusted_duration_minutes:.1f} min")
                    
                    with col3:
                        st.write(f"**Safety Score:** {route.safety_score:.1f}/10")
    
    # About Page
    elif page == "About":
        st.header("ℹ️ About Weather-Aware EV Routing")
        
        st.markdown("""
        ## Overview
        
        The Weather-Aware EV Routing System is a comprehensive solution for electric vehicle route planning that takes into account:
        
        - **Weather Conditions**: Real-time weather data and its impact on EV performance
        - **Charging Infrastructure**: Available charging stations and their characteristics
        - **Traffic Patterns**: Current traffic conditions and historical data
        - **Vehicle Specifications**: Range, charging speed, and efficiency parameters
        
        ## Features
        
        ### 🚗 Route Planning
        - Generate optimal routes based on weather conditions
        - Consider vehicle range and charging requirements
        - Adjust for weather-related performance impacts
        
        ### 🌤️ Weather Analysis
        - Real-time weather data integration
        - Weather sensitivity scoring for EV routes
        - Weather-based recommendations and alerts
        
        ### 🔌 Charging Stations
        - Comprehensive charging station database
        - Station availability and pricing information
        - Optimal charging stop recommendations
        
        ### 📊 System Monitoring
        - Real-time system health monitoring
        - Performance metrics and statistics
        - Route history and analytics
        
        ## Technology Stack
        
        - **Backend**: Python with pandas, numpy, and scikit-learn
        - **APIs**: OpenWeatherMap, OpenRouteService, and charging station APIs
        - **Frontend**: Streamlit for interactive web interface
        - **Visualization**: Plotly and Folium for maps and charts
        
        ## Use Cases
        
        1. **Daily Commuting**: Plan weather-optimized routes for daily travel
        2. **Long-Distance Travel**: Multi-stop journeys with charging planning
        3. **Fleet Management**: Optimize routes for electric vehicle fleets
        4. **Emergency Planning**: Weather-aware routing for emergency situations
        
        ## Getting Started
        
        1. Enter your origin and destination coordinates
        2. Specify your vehicle specifications
        3. Set your preferences for weather tolerance and charging
        4. Generate your weather-aware route
        5. Review recommendations and charging stops
        
        ## Support
        
        For technical support or feature requests, please refer to the project documentation or contact the development team.
        """)
        
        # System information
        st.subheader("System Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Version:** 1.0.0")
            st.write("**Last Updated:** 2024")
            st.write("**Python Version:** 3.8+")
        
        with col2:
            st.write("**Framework:** Streamlit")
            st.write("**Data Sources:** Multiple APIs")
            st.write("**License:** MIT")

if __name__ == "__main__":
    main()
