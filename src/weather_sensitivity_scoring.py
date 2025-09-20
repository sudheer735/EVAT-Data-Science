"""
Weather Sensitivity Scoring Logic for EV Routes
Analyzes weather conditions and calculates sensitivity scores for electric vehicle routing
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class WeatherSensitivityScorer:
    """
    Advanced weather sensitivity scoring system for EV routing.
    Considers multiple weather factors and their impact on EV performance and safety.
    """
    
    def __init__(self, dataset_path: str = "data/Combined_Weather_Charger_Traffic.csv"):
        """Initialize the weather sensitivity scorer with dataset."""
        self.dataset = self.load_dataset(dataset_path)
        self.weather_weights = self._initialize_weather_weights()
        self.ev_impact_factors = self._initialize_ev_impact_factors()
        
    def load_dataset(self, dataset_path: str) -> pd.DataFrame:
        """Load the weather dataset."""
        try:
            df = pd.read_csv(dataset_path)
            logger.info(f"Loaded weather dataset with {len(df)} records")
            return df
        except FileNotFoundError:
            logger.error(f"Dataset not found at {dataset_path}")
            return pd.DataFrame()
    
    def _initialize_weather_weights(self) -> Dict:
        """Initialize weights for different weather factors."""
        return {
            'temperature': {
                'weight': 0.3,
                'optimal_range': (15, 25),  # Celsius
                'severe_thresholds': {
                    'cold': -5,
                    'hot': 35
                }
            },
            'precipitation': {
                'weight': 0.25,
                'light_threshold': 2.5,  # mm/h
                'moderate_threshold': 10,  # mm/h
                'heavy_threshold': 25  # mm/h
            },
            'wind': {
                'weight': 0.15,
                'moderate_threshold': 15,  # m/s
                'strong_threshold': 25  # m/s
            },
            'visibility': {
                'weight': 0.2,
                'good_threshold': 10000,  # meters
                'poor_threshold': 1000,  # meters
                'very_poor_threshold': 200  # meters
            },
            'humidity': {
                'weight': 0.1,
                'high_threshold': 80  # percentage
            }
        }
    
    def _initialize_ev_impact_factors(self) -> Dict:
        """Initialize EV-specific impact factors."""
        return {
            'battery_efficiency': {
                'cold_impact': 0.2,  # 20% reduction below 0°C
                'hot_impact': 0.15,  # 15% reduction above 35°C
                'optimal_temp_range': (15, 25)
            },
            'charging_speed': {
                'cold_impact': 0.3,  # 30% slower below 0°C
                'hot_impact': 0.2,  # 20% slower above 35°C
                'rain_impact': 0.1  # 10% slower in heavy rain
            },
            'safety_factors': {
                'wet_road_multiplier': 1.5,  # 50% increased stopping distance
                'ice_road_multiplier': 3.0,  # 200% increased stopping distance
                'visibility_impact': 0.8  # 20% speed reduction in poor visibility
            }
        }
    
    def calculate_weather_sensitivity_score(self, weather_data: Dict) -> Dict:
        """
        Calculate comprehensive weather sensitivity score.
        
        Args:
            weather_data: Dictionary containing weather information
            
        Returns:
            Dictionary with detailed sensitivity analysis
        """
        if not weather_data or 'main' not in weather_data:
            return self._get_default_sensitivity_score()
        
        main = weather_data['main']
        weather = weather_data.get('weather', [{}])[0]
        
        # Extract weather parameters
        temp = main.get('temp', 20)
        temp_max = main.get('temp_max', temp)
        temp_min = main.get('temp_min', temp)
        humidity = main.get('humidity', 50)
        pressure = main.get('pressure', 1013)
        
        # Precipitation
        rain_1h = weather_data.get('rain', {}).get('1h', 0)
        snow_1h = weather_data.get('snow', {}).get('1h', 0)
        total_precipitation = rain_1h + snow_1h
        
        # Wind
        wind_speed = weather_data.get('wind', {}).get('speed', 0)
        wind_gust = weather_data.get('wind', {}).get('gust', wind_speed)
        
        # Visibility
        visibility = weather_data.get('visibility', 10000)
        
        # Calculate individual component scores
        temp_score = self._calculate_temperature_score(temp, temp_max, temp_min)
        precip_score = self._calculate_precipitation_score(total_precipitation, weather)
        wind_score = self._calculate_wind_score(wind_speed, wind_gust)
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
        
        # Calculate EV-specific impacts
        ev_impacts = self._calculate_ev_impacts(temp, total_precipitation, visibility)
        
        # Determine severity level
        severity = self._determine_severity_level(overall_score, ev_impacts)
        
        # Generate recommendations
        recommendations = self._generate_weather_recommendations(
            temp_score, precip_score, wind_score, visibility_score, ev_impacts
        )
        
        return {
            'overall_score': round(overall_score, 2),
            'severity_level': severity,
            'component_scores': {
                'temperature': round(temp_score, 2),
                'precipitation': round(precip_score, 2),
                'wind': round(wind_score, 2),
                'visibility': round(visibility_score, 2),
                'humidity': round(humidity_score, 2)
            },
            'ev_impacts': ev_impacts,
            'weather_conditions': {
                'temperature_c': temp,
                'precipitation_mmh': total_precipitation,
                'wind_speed_ms': wind_speed,
                'visibility_m': visibility,
                'humidity_percent': humidity,
                'weather_main': weather.get('main', 'Unknown'),
                'weather_description': weather.get('description', 'Unknown')
            },
            'recommendations': recommendations,
            'calculated_at': datetime.now().isoformat()
        }
    
    def _calculate_temperature_score(self, temp: float, temp_max: float, temp_min: float) -> float:
        """Calculate temperature sensitivity score (0-10)."""
        weights = self.weather_weights['temperature']
        optimal_min, optimal_max = weights['optimal_range']
        cold_threshold = weights['severe_thresholds']['cold']
        hot_threshold = weights['severe_thresholds']['hot']
        
        score = 0
        
        # Extreme cold
        if temp <= cold_threshold:
            score = 10
        elif temp < 0:
            score = 8
        elif temp < optimal_min:
            score = 4
        
        # Extreme heat
        elif temp >= hot_threshold:
            score = 10
        elif temp > 30:
            score = 6
        elif temp > optimal_max:
            score = 3
        
        # Temperature range consideration
        temp_range = temp_max - temp_min
        if temp_range > 20:  # Large temperature variation
            score += 2
        
        return min(score, 10)
    
    def _calculate_precipitation_score(self, precipitation: float, weather: Dict) -> float:
        """Calculate precipitation sensitivity score (0-10)."""
        weights = self.weather_weights['precipitation']
        light_threshold = weights['light_threshold']
        moderate_threshold = weights['moderate_threshold']
        heavy_threshold = weights['heavy_threshold']
        
        score = 0
        
        # Precipitation intensity
        if precipitation >= heavy_threshold:
            score = 10
        elif precipitation >= moderate_threshold:
            score = 7
        elif precipitation >= light_threshold:
            score = 4
        elif precipitation > 0:
            score = 2
        
        # Weather type consideration
        weather_main = weather.get('main', '').lower()
        if weather_main in ['thunderstorm', 'squall']:
            score = max(score, 9)
        elif weather_main in ['snow', 'sleet']:
            score = max(score, 8)
        elif weather_main in ['drizzle', 'rain']:
            score = max(score, 5)
        elif weather_main in ['mist', 'fog']:
            score = max(score, 6)
        
        return min(score, 10)
    
    def _calculate_wind_score(self, wind_speed: float, wind_gust: float) -> float:
        """Calculate wind sensitivity score (0-10)."""
        weights = self.weather_weights['wind']
        moderate_threshold = weights['moderate_threshold']
        strong_threshold = weights['strong_threshold']
        
        score = 0
        
        # Wind speed
        if wind_speed >= strong_threshold:
            score = 8
        elif wind_speed >= moderate_threshold:
            score = 5
        elif wind_speed >= 10:
            score = 3
        
        # Wind gusts
        if wind_gust >= strong_threshold * 1.5:
            score = max(score, 9)
        elif wind_gust >= strong_threshold:
            score = max(score, 7)
        
        return min(score, 10)
    
    def _calculate_visibility_score(self, visibility: float, weather: Dict) -> float:
        """Calculate visibility sensitivity score (0-10)."""
        weights = self.weather_weights['visibility']
        good_threshold = weights['good_threshold']
        poor_threshold = weights['poor_threshold']
        very_poor_threshold = weights['very_poor_threshold']
        
        score = 0
        
        if visibility <= very_poor_threshold:
            score = 10
        elif visibility <= poor_threshold:
            score = 8
        elif visibility <= good_threshold:
            score = 5
        elif visibility < good_threshold * 2:
            score = 2
        
        # Weather condition impact
        weather_main = weather.get('main', '').lower()
        if weather_main in ['fog', 'mist', 'haze']:
            score = max(score, 7)
        
        return min(score, 10)
    
    def _calculate_humidity_score(self, humidity: float) -> float:
        """Calculate humidity sensitivity score (0-10)."""
        weights = self.weather_weights['humidity']
        high_threshold = weights['high_threshold']
        
        score = 0
        
        if humidity >= high_threshold:
            score = 3  # High humidity affects comfort and visibility
        elif humidity >= 60:
            score = 1
        
        return min(score, 10)
    
    def _calculate_ev_impacts(self, temp: float, precipitation: float, visibility: float) -> Dict:
        """Calculate EV-specific impacts of weather conditions."""
        impacts = self.ev_impact_factors
        
        # Battery efficiency impact
        battery_efficiency = 1.0
        if temp < 0:
            battery_efficiency -= impacts['battery_efficiency']['cold_impact']
        elif temp > 35:
            battery_efficiency -= impacts['battery_efficiency']['hot_impact']
        
        # Charging speed impact
        charging_speed = 1.0
        if temp < 0:
            charging_speed -= impacts['charging_speed']['cold_impact']
        elif temp > 35:
            charging_speed -= impacts['charging_speed']['hot_impact']
        
        if precipitation > 10:  # Heavy rain
            charging_speed -= impacts['charging_speed']['rain_impact']
        
        # Safety factors
        safety_multiplier = 1.0
        if precipitation > 0:
            safety_multiplier *= impacts['safety_factors']['wet_road_multiplier']
        if temp < 0 and precipitation > 0:  # Potential ice
            safety_multiplier *= impacts['safety_factors']['ice_road_multiplier']
        if visibility < 1000:
            safety_multiplier *= impacts['safety_factors']['visibility_impact']
        
        return {
            'battery_efficiency_factor': max(0.5, battery_efficiency),
            'charging_speed_factor': max(0.3, charging_speed),
            'safety_multiplier': safety_multiplier,
            'range_reduction_percent': (1 - battery_efficiency) * 100,
            'charging_time_increase_percent': (1 - charging_speed) * 100
        }
    
    def _determine_severity_level(self, overall_score: float, ev_impacts: Dict) -> str:
        """Determine overall severity level based on score and EV impacts."""
        if overall_score >= 8 or ev_impacts['safety_multiplier'] >= 2.0:
            return 'severe'
        elif overall_score >= 6 or ev_impacts['safety_multiplier'] >= 1.5:
            return 'high'
        elif overall_score >= 4 or ev_impacts['range_reduction_percent'] >= 20:
            return 'moderate'
        elif overall_score >= 2:
            return 'low'
        else:
            return 'minimal'
    
    def _generate_weather_recommendations(self, temp_score: float, precip_score: float,
                                        wind_score: float, visibility_score: float,
                                        ev_impacts: Dict) -> List[Dict]:
        """Generate weather-based recommendations for EV routing."""
        recommendations = []
        
        # Temperature recommendations
        if temp_score >= 7:
            recommendations.append({
                'type': 'temperature',
                'priority': 'high',
                'message': 'Extreme temperature conditions detected. Battery efficiency significantly reduced.',
                'action': 'Plan for longer charging stops and reduced range.',
                'impact': 'High'
            })
        elif temp_score >= 4:
            recommendations.append({
                'type': 'temperature',
                'priority': 'medium',
                'message': 'Temperature conditions may affect battery performance.',
                'action': 'Monitor battery levels more frequently.',
                'impact': 'Medium'
            })
        
        # Precipitation recommendations
        if precip_score >= 7:
            recommendations.append({
                'type': 'precipitation',
                'priority': 'high',
                'message': 'Heavy precipitation conditions. Reduced visibility and road safety.',
                'action': 'Reduce speed and increase following distance.',
                'impact': 'High'
            })
        elif precip_score >= 4:
            recommendations.append({
                'type': 'precipitation',
                'priority': 'medium',
                'message': 'Wet conditions expected. Plan for longer travel times.',
                'action': 'Allow extra time for journey.',
                'impact': 'Medium'
            })
        
        # Wind recommendations
        if wind_score >= 6:
            recommendations.append({
                'type': 'wind',
                'priority': 'medium',
                'message': 'Strong wind conditions may affect vehicle stability.',
                'action': 'Reduce speed and be cautious on exposed roads.',
                'impact': 'Medium'
            })
        
        # Visibility recommendations
        if visibility_score >= 7:
            recommendations.append({
                'type': 'visibility',
                'priority': 'high',
                'message': 'Poor visibility conditions. Safety risk increased.',
                'action': 'Use headlights and reduce speed significantly.',
                'impact': 'High'
            })
        elif visibility_score >= 4:
            recommendations.append({
                'type': 'visibility',
                'priority': 'medium',
                'message': 'Reduced visibility conditions.',
                'action': 'Increase following distance and use headlights.',
                'impact': 'Medium'
            })
        
        # EV-specific recommendations
        if ev_impacts['range_reduction_percent'] >= 30:
            recommendations.append({
                'type': 'ev_performance',
                'priority': 'high',
                'message': f"Battery range reduced by {ev_impacts['range_reduction_percent']:.1f}% due to weather.",
                'action': 'Plan additional charging stops or delay trip.',
                'impact': 'High'
            })
        elif ev_impacts['range_reduction_percent'] >= 15:
            recommendations.append({
                'type': 'ev_performance',
                'priority': 'medium',
                'message': f"Battery range reduced by {ev_impacts['range_reduction_percent']:.1f}% due to weather.",
                'action': 'Monitor battery levels and plan charging stops.',
                'impact': 'Medium'
            })
        
        if ev_impacts['charging_time_increase_percent'] >= 25:
            recommendations.append({
                'type': 'charging',
                'priority': 'medium',
                'message': f"Charging time increased by {ev_impacts['charging_time_increase_percent']:.1f}% due to weather.",
                'action': 'Allow extra time for charging stops.',
                'impact': 'Medium'
            })
        
        return recommendations
    
    def _get_default_sensitivity_score(self) -> Dict:
        """Get default sensitivity score when no weather data is available."""
        return {
            'overall_score': 0.0,
            'severity_level': 'unknown',
            'component_scores': {
                'temperature': 0.0,
                'precipitation': 0.0,
                'wind': 0.0,
                'visibility': 0.0,
                'humidity': 0.0
            },
            'ev_impacts': {
                'battery_efficiency_factor': 1.0,
                'charging_speed_factor': 1.0,
                'safety_multiplier': 1.0,
                'range_reduction_percent': 0.0,
                'charging_time_increase_percent': 0.0
            },
            'weather_conditions': {
                'temperature_c': 20,
                'precipitation_mmh': 0,
                'wind_speed_ms': 0,
                'visibility_m': 10000,
                'humidity_percent': 50,
                'weather_main': 'Unknown',
                'weather_description': 'No data available'
            },
            'recommendations': [],
            'calculated_at': datetime.now().isoformat()
        }
    
    def analyze_route_weather_sensitivity(self, route_weather_data: List[Dict]) -> Dict:
        """
        Analyze weather sensitivity for an entire route.
        
        Args:
            route_weather_data: List of weather data dictionaries along route
            
        Returns:
            Dictionary containing route-level weather analysis
        """
        if not route_weather_data:
            return self._get_default_route_analysis()
        
        segment_analyses = []
        for i, weather_data in enumerate(route_weather_data):
            analysis = self.calculate_weather_sensitivity_score(weather_data['weather'])
            analysis['segment'] = i
            analysis['location'] = {
                'lat': weather_data['lat'],
                'lon': weather_data['lon']
            }
            segment_analyses.append(analysis)
        
        # Calculate route-level metrics
        overall_scores = [analysis['overall_score'] for analysis in segment_analyses]
        severity_levels = [analysis['severity_level'] for analysis in segment_analyses]
        
        # Find most severe segment
        max_score_idx = np.argmax(overall_scores)
        most_severe_segment = segment_analyses[max_score_idx]
        
        # Calculate route statistics
        route_stats = {
            'total_segments': len(segment_analyses),
            'avg_score': np.mean(overall_scores),
            'max_score': np.max(overall_scores),
            'min_score': np.min(overall_scores),
            'score_std': np.std(overall_scores),
            'severe_segments': len([s for s in severity_levels if s in ['severe', 'high']]),
            'moderate_segments': len([s for s in severity_levels if s == 'moderate']),
            'low_segments': len([s for s in severity_levels if s in ['low', 'minimal']])
        }
        
        # Generate route-level recommendations
        route_recommendations = self._generate_route_recommendations(route_stats, most_severe_segment)
        
        return {
            'route_analysis': route_stats,
            'most_severe_segment': most_severe_segment,
            'segment_analyses': segment_analyses,
            'route_recommendations': route_recommendations,
            'overall_route_severity': self._determine_route_severity(route_stats),
            'calculated_at': datetime.now().isoformat()
        }
    
    def _get_default_route_analysis(self) -> Dict:
        """Get default route analysis when no data is available."""
        return {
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
            'route_recommendations': [],
            'overall_route_severity': 'unknown',
            'calculated_at': datetime.now().isoformat()
        }
    
    def _generate_route_recommendations(self, route_stats: Dict, most_severe_segment: Dict) -> List[Dict]:
        """Generate route-level recommendations based on analysis."""
        recommendations = []
        
        if route_stats['severe_segments'] > 0:
            recommendations.append({
                'type': 'route_planning',
                'priority': 'high',
                'message': f"Route contains {route_stats['severe_segments']} segments with severe weather conditions.",
                'action': 'Consider alternative route or delay trip.',
                'impact': 'High'
            })
        
        if route_stats['avg_score'] >= 6:
            recommendations.append({
                'type': 'route_planning',
                'priority': 'medium',
                'message': f"Route has high average weather sensitivity score ({route_stats['avg_score']:.1f}/10).",
                'action': 'Plan for longer travel time and additional charging stops.',
                'impact': 'Medium'
            })
        
        if most_severe_segment and most_severe_segment['severity_level'] in ['severe', 'high']:
            recommendations.append({
                'type': 'route_segment',
                'priority': 'high',
                'message': f"Most severe weather at segment {most_severe_segment['segment']} with score {most_severe_segment['overall_score']:.1f}/10.",
                'action': 'Consider avoiding this segment or taking extra precautions.',
                'impact': 'High'
            })
        
        return recommendations
    
    def _determine_route_severity(self, route_stats: Dict) -> str:
        """Determine overall route severity level."""
        if route_stats['severe_segments'] > 0 or route_stats['max_score'] >= 8:
            return 'severe'
        elif route_stats['severe_segments'] + route_stats['moderate_segments'] > route_stats['total_segments'] * 0.5:
            return 'high'
        elif route_stats['avg_score'] >= 4:
            return 'moderate'
        elif route_stats['avg_score'] >= 2:
            return 'low'
        else:
            return 'minimal'


def main():
    """Example usage of the Weather Sensitivity Scorer."""
    print("=== Weather Sensitivity Scoring Demo ===\n")
    
    # Initialize the scorer
    scorer = WeatherSensitivityScorer()
    
    # Example weather data from the dataset
    sample_weather = {
        'main': {
            'temp': 26.3,
            'temp_max': 38.4,
            'temp_min': 18.2,
            'humidity': 65,
            'pressure': 1013
        },
        'weather': [{
            'main': 'Clear',
            'description': 'clear sky'
        }],
        'rain': {'1h': 0.0},
        'wind': {'speed': 8, 'gust': 12},
        'visibility': 10000
    }
    
    print("1. Analyzing single weather condition:")
    sensitivity_analysis = scorer.calculate_weather_sensitivity_score(sample_weather)
    
    print(f"   Overall Score: {sensitivity_analysis['overall_score']}/10")
    print(f"   Severity Level: {sensitivity_analysis['severity_level']}")
    print(f"   Component Scores:")
    for component, score in sensitivity_analysis['component_scores'].items():
        print(f"     {component}: {score}/10")
    
    print(f"\n   EV Impacts:")
    for impact, value in sensitivity_analysis['ev_impacts'].items():
        print(f"     {impact}: {value}")
    
    print(f"\n   Recommendations:")
    for i, rec in enumerate(sensitivity_analysis['recommendations'], 1):
        print(f"     {i}. [{rec['priority'].upper()}] {rec['message']}")
    
    # Example route analysis
    print("\n2. Analyzing route weather sensitivity:")
    route_weather_data = [
        {'lat': 48.4251, 'lon': -123.3638, 'weather': sample_weather},
        {'lat': 48.4300, 'lon': -123.3600, 'weather': sample_weather},
        {'lat': 48.4400, 'lon': -123.3500, 'weather': sample_weather}
    ]
    
    route_analysis = scorer.analyze_route_weather_sensitivity(route_weather_data)
    
    print(f"   Route Statistics:")
    for key, value in route_analysis['route_analysis'].items():
        print(f"     {key}: {value}")
    
    print(f"   Overall Route Severity: {route_analysis['overall_route_severity']}")
    
    print(f"\n   Route Recommendations:")
    for i, rec in enumerate(route_analysis['route_recommendations'], 1):
        print(f"     {i}. [{rec['priority'].upper()}] {rec['message']}")


if __name__ == "__main__":
    main()
