"""
Enhanced API Integration for Weather-Aware Routing
Integrates with the Combined_Weather_Charger_Traffic.csv dataset
"""

import pandas as pd
import numpy as np
import requests
import yaml
import json
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class EnhancedAPIIntegration:
    """
    Enhanced API integration that works with the existing dataset
    and provides real-time data collection capabilities.
    """
    
    def __init__(self, dataset_path: str = "data/Combined_Weather_Charger_Traffic.csv"):
        """Initialize with the existing dataset."""
        self.dataset_path = dataset_path
        self.dataset = self.load_dataset()
        self.api_keys = self.load_api_keys()
        
    def load_dataset(self) -> pd.DataFrame:
        """Load the combined weather, charger, and traffic dataset."""
        try:
            df = pd.read_csv(self.dataset_path)
            logger.info(f"Loaded dataset with {len(df)} records")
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
    
    def get_weather_for_location(self, lat: float, lon: float) -> Dict:
        """
        Get current weather data for a specific location.
        Falls back to dataset data if API is unavailable.
        """
        # Try API first
        if self.api_keys.get('openweathermap'):
            try:
                url = "http://api.openweathermap.org/data/2.5/weather"
                params = {
                    'lat': lat,
                    'lon': lon,
                    'appid': self.api_keys['openweathermap'],
                    'units': 'metric'
                }
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    return response.json()
            except Exception as e:
                logger.warning(f"Weather API failed: {e}")
        
        # Fallback to dataset data
        return self._get_weather_from_dataset(lat, lon)
    
    def _get_weather_from_dataset(self, lat: float, lon: float) -> Dict:
        """Get weather data from the dataset for the given location."""
        # Find the closest record in the dataset
        if self.dataset.empty:
            return self._get_default_weather()
        
        # Calculate distances to find closest record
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
        
        # Convert dataset data to weather API format
        return {
            'main': {
                'temp': closest_row.get('TAVG', 20),
                'temp_max': closest_row.get('TMAX', 25),
                'temp_min': closest_row.get('TMIN', 15),
                'humidity': 60  # Default value
            },
            'weather': [{
                'main': 'Clear' if closest_row.get('PRCP', 0) == 0 else 'Rain',
                'description': 'clear sky' if closest_row.get('PRCP', 0) == 0 else 'light rain'
            }],
            'rain': {'1h': closest_row.get('PRCP', 0)},
            'wind': {'speed': 5},  # Default value
            'visibility': 10000,  # Default value
            'source': 'dataset'
        }
    
    def get_charging_stations_for_location(self, lat: float, lon: float, 
                                         radius_km: float = 10) -> List[Dict]:
        """
        Get charging stations near a location.
        Uses dataset data and optionally API data.
        """
        stations = []
        
        # Get stations from dataset
        dataset_stations = self._get_chargers_from_dataset(lat, lon, radius_km)
        stations.extend(dataset_stations)
        
        # Try to get additional stations from API
        if self.api_keys.get('openchargemap'):
            try:
                api_stations = self._get_chargers_from_api(lat, lon, radius_km)
                stations.extend(api_stations)
            except Exception as e:
                logger.warning(f"Charging station API failed: {e}")
        
        return stations
    
    def _get_chargers_from_dataset(self, lat: float, lon: float, 
                                  radius_km: float) -> List[Dict]:
        """Get charging stations from the dataset."""
        stations = []
        
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                # Calculate distance
                distance = self._calculate_distance(
                    lat, lon, row['Latitude'], row['Longitude']
                )
                
                if distance <= radius_km:
                    station = {
                        'ID': row.get('InfrastructureID', 'Unknown'),
                        'AddressInfo': {
                            'Latitude': row['Latitude'],
                            'Longitude': row['Longitude'],
                            'Title': f"Station {row.get('InfrastructureID', 'Unknown')}",
                            'AddressLine1': f"Location at {row['Latitude']:.4f}, {row['Longitude']:.4f}"
                        },
                        'UsageType': {
                            'Title': 'Public'
                        },
                        'StatusType': {
                            'Title': 'Operational'
                        },
                        'RatePerHour': row.get('RatePerHour', 'Unknown'),
                        'MaxTime': row.get('MaxTime', 'Unknown'),
                        'source': 'dataset'
                    }
                    stations.append(station)
        
        return stations
    
    def _get_chargers_from_api(self, lat: float, lon: float, 
                              radius_km: float) -> List[Dict]:
        """Get charging stations from OpenChargeMap API."""
        try:
            url = "https://api.openchargemap.io/v3/poi/"
            params = {
                'output': 'json',
                'latitude': lat,
                'longitude': lon,
                'distance': radius_km,
                'maxresults': 10,
                'key': self.api_keys['openchargemap']
            }
            
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                stations = response.json()
                for station in stations:
                    station['source'] = 'api'
                return stations
        except Exception as e:
            logger.error(f"Error fetching charging stations from API: {e}")
        
        return []
    
    def get_traffic_data_for_route(self, origin: Tuple[float, float], 
                                  destination: Tuple[float, float]) -> Dict:
        """
        Get traffic data for a route.
        Uses dataset traffic information and optionally API data.
        """
        traffic_data = {
            'incidents': [],
            'congestion_level': 'normal',
            'source': 'dataset'
        }
        
        # Get traffic data from dataset
        dataset_traffic = self._get_traffic_from_dataset(origin, destination)
        traffic_data.update(dataset_traffic)
        
        # Try to get additional traffic data from API
        if self.api_keys.get('tomtom'):
            try:
                api_traffic = self._get_traffic_from_api(origin, destination)
                if api_traffic.get('incidents'):
                    traffic_data['incidents'].extend(api_traffic['incidents'])
                    traffic_data['source'] = 'api'
            except Exception as e:
                logger.warning(f"Traffic API failed: {e}")
        
        return traffic_data
    
    def _get_traffic_from_dataset(self, origin: Tuple[float, float], 
                                 destination: Tuple[float, float]) -> Dict:
        """Get traffic data from the dataset."""
        # Find records in the route area
        route_incidents = []
        
        for _, row in self.dataset.iterrows():
            if pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
                # Check if this location is roughly on the route
                if self._is_on_route(origin, destination, 
                                   (row['Latitude'], row['Longitude'])):
                    
                    # Extract traffic information
                    traffic_label = row.get('Traffic_Label', '')
                    traffic_length = row.get('Traffic_Length', 0)
                    traffic_direction = row.get('Traffic_Direction', 'unknown')
                    
                    if traffic_length > 0:  # Only include if there's actual traffic data
                        incident = {
                            'id': f"dataset_{row.get('InfrastructureID', 'unknown')}",
                            'lat': row['Latitude'],
                            'lon': row['Longitude'],
                            'description': f"Traffic: {traffic_label}",
                            'length': traffic_length,
                            'direction': traffic_direction,
                            'severity': 'medium' if traffic_length > 20 else 'low',
                            'source': 'dataset'
                        }
                        route_incidents.append(incident)
        
        return {
            'incidents': route_incidents,
            'congestion_level': 'high' if len(route_incidents) > 5 else 'normal'
        }
    
    def _get_traffic_from_api(self, origin: Tuple[float, float], 
                             destination: Tuple[float, float]) -> Dict:
        """Get traffic data from TomTom API."""
        try:
            bbox = f"{origin[1]},{origin[0]},{destination[1]},{destination[0]}"
            url = "https://api.tomtom.com/traffic/services/4/incidentDetails"
            params = {
                'bbox': bbox,
                'key': self.api_keys['tomtom']
            }
            
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.error(f"Error fetching traffic data from API: {e}")
        
        return {'incidents': []}
    
    def collect_comprehensive_route_data(self, origin: Tuple[float, float], 
                                       destination: Tuple[float, float]) -> Dict:
        """
        Collect comprehensive data for a route using both dataset and APIs.
        """
        logger.info(f"Collecting comprehensive data for route from {origin} to {destination}")
        
        # Get weather data
        weather_data = self.get_weather_for_location(origin[0], origin[1])
        
        # Get charging stations
        charging_stations = self.get_charging_stations_for_location(
            destination[0], destination[1], radius_km=20
        )
        
        # Get traffic data
        traffic_data = self.get_traffic_data_for_route(origin, destination)
        
        # Calculate route metrics
        route_distance = self._calculate_distance(origin[0], origin[1], 
                                                destination[0], destination[1])
        
        return {
            'origin': origin,
            'destination': destination,
            'weather_data': weather_data,
            'charging_stations': charging_stations,
            'traffic_data': traffic_data,
            'route_distance_km': route_distance,
            'data_sources': {
                'weather': weather_data.get('source', 'unknown'),
                'charging': 'mixed' if any(s.get('source') == 'api' for s in charging_stations) else 'dataset',
                'traffic': traffic_data.get('source', 'unknown')
            },
            'timestamp': datetime.now().isoformat()
        }
    
    def _calculate_distance(self, lat1: float, lon1: float, 
                           lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers."""
        # Simple approximation for small distances
        return np.sqrt((lat2 - lat1)**2 + (lon2 - lon1)**2) * 111  # Rough km conversion
    
    def _is_on_route(self, origin: Tuple[float, float], 
                    destination: Tuple[float, float], 
                    point: Tuple[float, float]) -> bool:
        """Check if a point is roughly on the route between origin and destination."""
        # Simple check: if the point is within a reasonable distance of the direct line
        # This is a simplified version - in practice, you'd use more sophisticated routing
        origin_dist = self._calculate_distance(origin[0], origin[1], point[0], point[1])
        dest_dist = self._calculate_distance(destination[0], destination[1], point[0], point[1])
        total_dist = self._calculate_distance(origin[0], origin[1], destination[0], destination[1])
        
        # If the sum of distances to origin and destination is close to total distance,
        # the point is roughly on the route
        return abs((origin_dist + dest_dist) - total_dist) < 5  # 5km tolerance
    
    def _get_default_weather(self) -> Dict:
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
            'visibility': 10000,
            'source': 'default'
        }
    
    def get_dataset_statistics(self) -> Dict:
        """Get statistics about the loaded dataset."""
        if self.dataset.empty:
            return {'error': 'No dataset loaded'}
        
        stats = {
            'total_records': len(self.dataset),
            'unique_locations': len(self.dataset[['Latitude', 'Longitude']].drop_duplicates()),
            'weather_coverage': {
                'has_temperature': self.dataset['TAVG'].notna().sum(),
                'has_precipitation': self.dataset['PRCP'].notna().sum(),
                'has_max_temp': self.dataset['TMAX'].notna().sum(),
                'has_min_temp': self.dataset['TMIN'].notna().sum()
            },
            'charging_stations': {
                'total': len(self.dataset),
                'free_stations': len(self.dataset[self.dataset['RatePerHour'] == 'Free']),
                'paid_stations': len(self.dataset[self.dataset['RatePerHour'] != 'Free'])
            },
            'traffic_data': {
                'records_with_traffic': self.dataset['Traffic_Length'].notna().sum(),
                'avg_traffic_length': self.dataset['Traffic_Length'].mean(),
                'max_traffic_length': self.dataset['Traffic_Length'].max()
            }
        }
        
        return stats


def main():
    """Example usage of the Enhanced API Integration."""
    print("=== Enhanced API Integration Demo ===\n")
    
    # Initialize the integration
    api_integration = EnhancedAPIIntegration()
    
    # Get dataset statistics
    print("1. Dataset Statistics:")
    stats = api_integration.get_dataset_statistics()
    for category, data in stats.items():
        if isinstance(data, dict):
            print(f"   {category}:")
            for key, value in data.items():
                print(f"     {key}: {value}")
        else:
            print(f"   {category}: {data}")
    
    # Example coordinates from the dataset
    origin = (48.4251, -123.3638)
    destination = (48.4469, -123.3351)
    
    print(f"\n2. Collecting data for route from {origin} to {destination}:")
    
    # Collect comprehensive route data
    route_data = api_integration.collect_comprehensive_route_data(origin, destination)
    
    print(f"   - Weather source: {route_data['data_sources']['weather']}")
    print(f"   - Temperature: {route_data['weather_data']['main']['temp']}°C")
    print(f"   - Charging stations found: {len(route_data['charging_stations'])}")
    print(f"   - Traffic incidents: {len(route_data['traffic_data']['incidents'])}")
    print(f"   - Route distance: {route_data['route_distance_km']:.2f} km")
    
    print("\n3. Sample charging stations:")
    for i, station in enumerate(route_data['charging_stations'][:3], 1):
        print(f"   {i}. {station['AddressInfo']['Title']} - {station['RatePerHour']}")
    
    print("\n4. Sample traffic incidents:")
    for i, incident in enumerate(route_data['traffic_data']['incidents'][:3], 1):
        print(f"   {i}. {incident['description']} - Severity: {incident['severity']}")


if __name__ == "__main__":
    main()
