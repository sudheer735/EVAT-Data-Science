# Weather-Aware Routing System for Electric Vehicles

A comprehensive system that integrates weather data, charging station information, and traffic patterns to provide intelligent routing recommendations for electric vehicles.

## Overview

This system implements four key use cases for weather-aware EV routing:

1. **Weather, Charger, and Traffic Data Collection via APIs** - Collects real-time data from multiple sources
2. **Weather Sensitivity Scoring Logic for EV Routes** - Analyzes weather impact on EV performance
3. **Dynamic Routing Engine with Weather Adjustment** - Generates optimized routes considering weather conditions
4. **Real-Time Route Suggestions Integration** - Provides live updates and suggestions to mobile/web UI

## Dataset

The system uses the `Combined_Weather_Charger_Traffic.csv` dataset which contains:
- **Infrastructure Data**: Charging station locations, rates, and availability
- **Weather Data**: Temperature, precipitation, and weather conditions
- **Traffic Data**: Traffic patterns and congestion information
- **Geographic Data**: Latitude/longitude coordinates for all locations

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Weather-Aware Routing App                │
├─────────────────────────────────────────────────────────────┤
│  Use Case 1: Data Collection                               │
│  ├── Enhanced API Integration                              │
│  ├── Weather Data Collection                              │
│  ├── Charging Station Discovery                           │
│  └── Traffic Data Integration                             │
├─────────────────────────────────────────────────────────────┤
│  Use Case 2: Weather Sensitivity Scoring                  │
│  ├── Weather Sensitivity Scorer                           │
│  ├── EV Performance Impact Analysis                       │
│  └── Route Weather Analysis                               │
├─────────────────────────────────────────────────────────────┤
│  Use Case 3: Dynamic Routing Engine                       │
│  ├── Route Generation                                     │
│  ├── Weather-Adjusted Duration Calculation                │
│  ├── Charging Stop Optimization                          │
│  └── Safety & Efficiency Scoring                          │
├─────────────────────────────────────────────────────────────┤
│  Use Case 4: Real-Time UI Integration                     │
│  ├── Route Suggestions Generation                         │
│  ├── Real-Time Updates                                    │
│  ├── Weather & Traffic Alerts                             │
│  └── Charging Status Monitoring                           │
└─────────────────────────────────────────────────────────────┘
```

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd weather-aware-routing
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API keys** (optional):
   Create `config/api_keys.yaml` with your API keys:
   ```yaml
   openweathermap: "your_openweathermap_api_key"
   openchargemap: "your_openchargemap_api_key"
   tomtom: "your_tomtom_api_key"
   openrouteservice: "your_openrouteservice_api_key"
   ```

## Usage

### Command Line Interface

#### Run Full Demonstration
```bash
python src/main_weather_aware_routing.py --mode demo
```

#### Run with Custom Coordinates
```bash
python src/main_weather_aware_routing.py --mode demo \
  --origin "48.4251,-123.3638" \
  --destination "48.4469,-123.3351"
```

#### Interactive Mode
```bash
python src/main_weather_aware_routing.py --mode interactive
```

#### Export Route Data
```bash
python src/main_weather_aware_routing.py --mode demo --export "route_data.json"
```

### Programmatic Usage

```python
from src.main_weather_aware_routing import WeatherAwareRoutingApp

# Initialize the application
app = WeatherAwareRoutingApp("data/Combined_Weather_Charger_Traffic.csv")

# Generate a weather-aware route
origin = (48.4251, -123.3638)
destination = (48.4469, -123.3351)

route = app.routing_engine.generate_weather_aware_route(origin, destination)

print(f"Route ID: {route.route_id}")
print(f"Distance: {route.total_distance_km:.2f} km")
print(f"Duration: {route.weather_adjusted_duration_minutes:.1f} minutes")
print(f"Safety Score: {route.safety_score:.1f}/10")
```

## Use Cases Detailed

### Use Case 1: Data Collection via APIs

**File**: `src/enhanced_api_integration.py`

**Features**:
- Real-time weather data collection from OpenWeatherMap API
- Charging station discovery from OpenChargeMap API
- Traffic data integration from TomTom API
- Fallback to dataset data when APIs are unavailable
- Data caching and optimization

**Key Methods**:
- `get_weather_for_location(lat, lon)` - Get weather data for coordinates
- `get_charging_stations_for_location(lat, lon, radius)` - Find nearby charging stations
- `get_traffic_data_for_route(origin, destination)` - Get traffic data for route
- `collect_comprehensive_route_data(origin, destination)` - Collect all data for a route

### Use Case 2: Weather Sensitivity Scoring

**File**: `src/weather_sensitivity_scoring.py`

**Features**:
- Multi-factor weather analysis (temperature, precipitation, wind, visibility, humidity)
- EV-specific impact calculations (battery efficiency, charging speed, safety)
- Route-level weather analysis
- Intelligent recommendation generation

**Key Methods**:
- `calculate_weather_sensitivity_score(weather_data)` - Calculate weather sensitivity (0-10)
- `analyze_route_weather_sensitivity(route_weather_data)` - Analyze entire route
- `_calculate_ev_impacts(temp, precipitation, visibility)` - Calculate EV-specific impacts

**Scoring Factors**:
- **Temperature**: Optimal range 15-25°C, severe impact below 0°C or above 35°C
- **Precipitation**: Light (2.5mm/h), moderate (10mm/h), heavy (25mm/h)
- **Wind**: Moderate (15 m/s), strong (25 m/s)
- **Visibility**: Good (10km), poor (1km), very poor (200m)
- **Humidity**: High impact above 80%

### Use Case 3: Dynamic Routing Engine

**File**: `src/dynamic_routing_engine.py`

**Features**:
- Weather-adjusted route generation
- Charging stop optimization
- Safety and efficiency scoring
- Real-time route adaptation
- Multiple route alternatives

**Key Methods**:
- `generate_weather_aware_route(origin, destination, vehicle_specs, preferences)` - Generate optimized route
- `_adjust_segments_for_weather(segments, weather_analysis)` - Adjust route for weather
- `_find_optimal_charging_stops(segments, vehicle_specs, preferences)` - Find charging stops
- `_calculate_safety_score(segments, weather_analysis)` - Calculate safety score

**Route Optimization**:
- Weather-adjusted travel duration
- Charging stop placement based on range and weather
- Safety considerations for adverse weather
- Efficiency optimization for battery usage

### Use Case 4: Real-Time UI Integration

**File**: `src/realtime_ui_integration.py`

**Features**:
- Multiple route suggestions generation
- Real-time weather and traffic alerts
- Charging status monitoring
- Session management
- WebSocket support for live updates

**Key Methods**:
- `generate_route_suggestions(origin, destination, preferences, session_id)` - Generate UI suggestions
- `update_route_with_current_location(session_id, current_location, battery_level)` - Update route
- `check_weather_alerts(location)` - Check for weather alerts
- `check_traffic_alerts(origin, destination)` - Check for traffic alerts
- `start_real_time_monitoring(session_id, interval)` - Start live monitoring

## Configuration

### API Keys Configuration

Create `config/api_keys.yaml`:

```yaml
# Weather data
openweathermap: "your_api_key_here"

# Charging stations
openchargemap: "your_api_key_here"

# Traffic data
tomtom: "your_api_key_here"

# Routing
openrouteservice: "your_api_key_here"
```

### Settings Configuration

Create `config/settings.yaml`:

```yaml
# Default vehicle specifications
vehicle:
  range_km: 300
  charging_speed_kw: 50
  battery_capacity_kwh: 60
  efficiency_wh_per_km: 200

# Default user preferences
preferences:
  max_weather_tolerance: 6.0
  prefer_fast_charging: true
  max_charging_stops: 3
  safety_priority: "high"
  efficiency_priority: "medium"

# Monitoring settings
monitoring:
  weather_check_interval_minutes: 10
  traffic_check_interval_minutes: 5
  charging_status_interval_minutes: 15
```

## Output Examples

### Route Recommendation

```json
{
  "route_id": "route_20241201_143022_1234",
  "origin": [48.4251, -123.3638],
  "destination": [48.4469, -123.3351],
  "total_distance_km": 15.2,
  "total_duration_minutes": 22.8,
  "weather_adjusted_duration_minutes": 28.5,
  "safety_score": 7.5,
  "efficiency_score": 8.2,
  "charging_stops": [
    {
      "station_id": "PSP002216",
      "lat": 48.4251,
      "lon": -123.3638,
      "charging_time_minutes": 35.0,
      "weather_impact_factor": 1.1,
      "distance_from_origin_km": 7.5,
      "station_type": "Regular parking fees apply",
      "cost_per_hour": "Regular parking fees apply"
    }
  ],
  "weather_analysis": {
    "overall_route_severity": "moderate",
    "route_analysis": {
      "total_segments": 5,
      "avg_score": 4.2,
      "max_score": 6.8,
      "severe_segments": 0,
      "moderate_segments": 2,
      "low_segments": 3
    }
  },
  "recommendations": [
    {
      "type": "weather_caution",
      "priority": "medium",
      "message": "Moderate weather impact expected. Plan for longer travel time.",
      "action": "Allow extra time for journey.",
      "impact": "Medium"
    }
  ]
}
```

### Weather Sensitivity Analysis

```json
{
  "overall_score": 4.2,
  "severity_level": "moderate",
  "component_scores": {
    "temperature": 3.5,
    "precipitation": 2.0,
    "wind": 1.0,
    "visibility": 8.0,
    "humidity": 2.0
  },
  "ev_impacts": {
    "battery_efficiency_factor": 0.85,
    "charging_speed_factor": 0.92,
    "safety_multiplier": 1.2,
    "range_reduction_percent": 15.0,
    "charging_time_increase_percent": 8.0
  },
  "weather_conditions": {
    "temperature_c": 26.3,
    "precipitation_mmh": 0.0,
    "wind_speed_ms": 8.0,
    "visibility_m": 10000,
    "humidity_percent": 65,
    "weather_main": "Clear",
    "weather_description": "clear sky"
  }
}
```

## Performance Metrics

The system provides several performance metrics:

- **Weather Sensitivity Score**: 0-10 scale indicating weather impact
- **Safety Score**: 0-10 scale indicating route safety
- **Efficiency Score**: 0-10 scale indicating route efficiency
- **Confidence Score**: 0-1 scale indicating recommendation confidence
- **Range Reduction**: Percentage reduction in EV range due to weather
- **Charging Time Increase**: Percentage increase in charging time due to weather

## Error Handling

The system includes comprehensive error handling:

- **API Failures**: Graceful fallback to dataset data
- **Invalid Coordinates**: Validation and error messages
- **Missing Data**: Default values and warnings
- **Network Issues**: Retry logic and timeouts
- **Data Validation**: Input sanitization and type checking

## Testing

Run the demonstration to test all components:

```bash
python src/main_weather_aware_routing.py --mode demo
```

Test individual components:

```bash
# Test data collection
python src/enhanced_api_integration.py

# Test weather scoring
python src/weather_sensitivity_scoring.py

# Test routing engine
python src/dynamic_routing_engine.py

# Test UI integration
python src/realtime_ui_integration.py
```

## Future Enhancements

1. **Machine Learning Integration**: Use ML models for better weather prediction and route optimization
2. **Real-Time Data Streaming**: WebSocket integration for live updates
3. **Mobile App Integration**: Native mobile app with GPS tracking
4. **Advanced Analytics**: Route performance analytics and user behavior insights
5. **Multi-Modal Routing**: Integration with public transportation
6. **Predictive Maintenance**: EV maintenance recommendations based on usage patterns

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

#
