#!/usr/bin/env python3
"""
Weather-Aware Routing System - Execution with Plots
Generates comprehensive visualizations and saves them to output folder
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import os
import json
from weather_aware_routing_consolidated import WeatherAwareRoutingSystem

# Set up plotting style
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

class WeatherRoutingVisualizer:
    """Generate comprehensive visualizations for weather-aware routing system."""
    
    def __init__(self, output_dir: str = "output"):
        """Initialize visualizer with output directory."""
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        print(f"📁 Output directory: {os.path.abspath(output_dir)}")
    
    def plot_dataset_overview(self, dataset: pd.DataFrame):
        """Plot dataset overview and statistics."""
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle('Dataset Overview - Combined Weather, Charger, and Traffic Data', fontsize=16, fontweight='bold')
        
        # 1. Temperature distribution
        axes[0, 0].hist(dataset['TAVG'].dropna(), bins=20, alpha=0.7, color='skyblue', edgecolor='black')
        axes[0, 0].set_title('Temperature Distribution (TAVG)')
        axes[0, 0].set_xlabel('Temperature (°C)')
        axes[0, 0].set_ylabel('Frequency')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Precipitation distribution
        axes[0, 1].hist(dataset['PRCP'].dropna(), bins=20, alpha=0.7, color='lightcoral', edgecolor='black')
        axes[0, 1].set_title('Precipitation Distribution (PRCP)')
        axes[0, 1].set_xlabel('Precipitation (mm)')
        axes[0, 1].set_ylabel('Frequency')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Charging station rates
        rate_counts = dataset['RatePerHour'].value_counts()
        axes[0, 2].pie(rate_counts.values, labels=rate_counts.index, autopct='%1.1f%%', startangle=90)
        axes[0, 2].set_title('Charging Station Rate Distribution')
        
        # 4. Geographic distribution
        scatter = axes[1, 0].scatter(dataset['Longitude'], dataset['Latitude'], 
                                    c=dataset['TAVG'], cmap='coolwarm', alpha=0.7, s=50)
        axes[1, 0].set_title('Geographic Distribution (Color = Temperature)')
        axes[1, 0].set_xlabel('Longitude')
        axes[1, 0].set_ylabel('Latitude')
        plt.colorbar(scatter, ax=axes[1, 0], label='Temperature (°C)')
        
        # 5. Traffic length distribution
        axes[1, 1].hist(dataset['Traffic_Length'].dropna(), bins=20, alpha=0.7, color='lightgreen', edgecolor='black')
        axes[1, 1].set_title('Traffic Length Distribution')
        axes[1, 1].set_xlabel('Traffic Length')
        axes[1, 1].set_ylabel('Frequency')
        axes[1, 1].grid(True, alpha=0.3)
        
        # 6. Weather correlation heatmap
        weather_cols = ['TAVG', 'PRCP', 'TMAX', 'TMIN']
        corr_matrix = dataset[weather_cols].corr()
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', center=0, ax=axes[1, 2])
        axes[1, 2].set_title('Weather Variables Correlation')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/01_dataset_overview.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Generated: Dataset Overview Plot")
    
    def plot_weather_analysis(self, weather_scores: list, weather_conditions: list):
        """Plot weather sensitivity analysis."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Weather Sensitivity Analysis', fontsize=16, fontweight='bold')
        
        # 1. Weather sensitivity scores
        scores = [w['overall_score'] for w in weather_scores]
        axes[0, 0].bar(range(len(scores)), scores, color='skyblue', alpha=0.7, edgecolor='black')
        axes[0, 0].set_title('Weather Sensitivity Scores by Location')
        axes[0, 0].set_xlabel('Location Index')
        axes[0, 0].set_ylabel('Sensitivity Score (0-10)')
        axes[0, 0].grid(True, alpha=0.3)
        axes[0, 0].axhline(y=5, color='red', linestyle='--', alpha=0.7, label='Moderate Threshold')
        axes[0, 0].legend()
        
        # 2. Component scores breakdown
        if weather_scores:
            components = ['temperature', 'precipitation', 'wind', 'visibility', 'humidity']
            component_scores = [weather_scores[0]['component_scores'][comp] for comp in components]
            axes[0, 1].bar(components, component_scores, color='lightcoral', alpha=0.7, edgecolor='black')
            axes[0, 1].set_title('Component Scores Breakdown')
            axes[0, 1].set_ylabel('Score (0-10)')
            axes[0, 1].tick_params(axis='x', rotation=45)
            axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Temperature vs Precipitation scatter
        temps = [w.get('weather_conditions', {}).get('temperature_c', 20) for w in weather_conditions]
        precip = [w.get('weather_conditions', {}).get('precipitation_mmh', 0) for w in weather_conditions]
        scatter = axes[1, 0].scatter(temps, precip, c=scores, cmap='viridis', s=100, alpha=0.7)
        axes[1, 0].set_title('Temperature vs Precipitation (Color = Sensitivity Score)')
        axes[1, 0].set_xlabel('Temperature (°C)')
        axes[1, 0].set_ylabel('Precipitation (mm/h)')
        plt.colorbar(scatter, ax=axes[1, 0], label='Sensitivity Score')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Severity level distribution
        severity_levels = [w['severity_level'] for w in weather_scores]
        severity_counts = pd.Series(severity_levels).value_counts()
        axes[1, 1].pie(severity_counts.values, labels=severity_counts.index, autopct='%1.1f%%', startangle=90)
        axes[1, 1].set_title('Weather Severity Level Distribution')
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/02_weather_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Generated: Weather Analysis Plot")
    
    def plot_route_analysis(self, routes: list):
        """Plot route analysis and comparisons."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Route Analysis and Comparison', fontsize=16, fontweight='bold')
        
        # 1. Route distances and durations
        distances = [r.get('total_distance_km', 0) for r in routes]
        durations = [r.get('weather_adjusted_duration_minutes', r.get('estimated_duration_minutes', 0)) for r in routes]
        route_types = [r.get('route_type', 'primary') for r in routes]
        
        colors = ['skyblue', 'lightcoral', 'lightgreen', 'gold']
        for i, (dist, dur, route_type) in enumerate(zip(distances, durations, route_types)):
            axes[0, 0].scatter(dist, dur, c=colors[i % len(colors)], s=100, alpha=0.7, label=route_type)
        
        axes[0, 0].set_title('Route Distance vs Duration')
        axes[0, 0].set_xlabel('Distance (km)')
        axes[0, 0].set_ylabel('Duration (minutes)')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Safety vs Efficiency scores
        safety_scores = [r.get('safety_score', 5) for r in routes]
        efficiency_scores = [r.get('efficiency_score', 5) for r in routes]
        
        for i, (safety, efficiency, route_type) in enumerate(zip(safety_scores, efficiency_scores, route_types)):
            axes[0, 1].scatter(safety, efficiency, c=colors[i % len(colors)], s=100, alpha=0.7, label=route_type)
        
        axes[0, 1].set_title('Safety vs Efficiency Scores')
        axes[0, 1].set_xlabel('Safety Score (0-10)')
        axes[0, 1].set_ylabel('Efficiency Score (0-10)')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Charging stops comparison
        charging_stops = [len(r.get('charging_stops', [])) for r in routes]
        axes[1, 0].bar(route_types, charging_stops, color=colors[:len(route_types)], alpha=0.7, edgecolor='black')
        axes[1, 0].set_title('Charging Stops by Route Type')
        axes[1, 0].set_ylabel('Number of Charging Stops')
        axes[1, 0].tick_params(axis='x', rotation=45)
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Weather impact on duration
        base_durations = [r.get('total_duration_minutes', 0) for r in routes]
        weather_adjusted = [r.get('weather_adjusted_duration_minutes', r.get('estimated_duration_minutes', 0)) for r in routes]
        
        x = np.arange(len(route_types))
        width = 0.35
        
        axes[1, 1].bar(x - width/2, base_durations, width, label='Base Duration', alpha=0.7, color='skyblue')
        axes[1, 1].bar(x + width/2, weather_adjusted, width, label='Weather-Adjusted', alpha=0.7, color='lightcoral')
        
        axes[1, 1].set_title('Duration Comparison: Base vs Weather-Adjusted')
        axes[1, 1].set_ylabel('Duration (minutes)')
        axes[1, 1].set_xticks(x)
        axes[1, 1].set_xticklabels(route_types, rotation=45)
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/03_route_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Generated: Route Analysis Plot")
    
    def plot_charging_analysis(self, charging_stops: list, dataset: pd.DataFrame):
        """Plot charging station analysis."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Charging Station Analysis', fontsize=16, fontweight='bold')
        
        # 1. Charging station geographic distribution
        axes[0, 0].scatter(dataset['Longitude'], dataset['Latitude'], 
                          c=dataset['TAVG'], cmap='coolwarm', alpha=0.6, s=50, label='All Stations')
        
        if charging_stops:
            stop_lons = [stop['lon'] for stop in charging_stops]
            stop_lats = [stop['lat'] for stop in charging_stops]
            axes[0, 0].scatter(stop_lons, stop_lats, c='red', s=100, marker='X', label='Selected Stops')
        
        axes[0, 0].set_title('Charging Station Geographic Distribution')
        axes[0, 0].set_xlabel('Longitude')
        axes[0, 0].set_ylabel('Latitude')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Charging time analysis
        if charging_stops:
            charging_times = [stop['charging_time_minutes'] for stop in charging_stops]
            weather_impacts = [stop['weather_impact_factor'] for stop in charging_stops]
            
            axes[0, 1].scatter(weather_impacts, charging_times, c='green', alpha=0.7, s=100)
            axes[0, 1].set_title('Weather Impact on Charging Time')
            axes[0, 1].set_xlabel('Weather Impact Factor')
            axes[0, 1].set_ylabel('Charging Time (minutes)')
            axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Station rate distribution
        rate_counts = dataset['RatePerHour'].value_counts()
        axes[1, 0].bar(range(len(rate_counts)), rate_counts.values, 
                       color=['skyblue', 'lightcoral', 'lightgreen', 'gold'][:len(rate_counts)], alpha=0.7)
        axes[1, 0].set_title('Charging Station Rate Distribution')
        axes[1, 0].set_xlabel('Rate Type')
        axes[1, 0].set_ylabel('Number of Stations')
        axes[1, 0].set_xticks(range(len(rate_counts)))
        axes[1, 0].set_xticklabels(rate_counts.index, rotation=45)
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Distance from origin analysis
        if charging_stops:
            distances = [stop['distance_from_origin_km'] for stop in charging_stops]
            axes[1, 1].hist(distances, bins=10, alpha=0.7, color='purple', edgecolor='black')
            axes[1, 1].set_title('Charging Stop Distance from Origin')
            axes[1, 1].set_xlabel('Distance (km)')
            axes[1, 1].set_ylabel('Frequency')
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/04_charging_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Generated: Charging Analysis Plot")
    
    def plot_performance_metrics(self, routes: list, weather_scores: list):
        """Plot performance metrics and recommendations."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Performance Metrics and System Analysis', fontsize=16, fontweight='bold')
        
        # 1. Overall performance radar chart
        if routes:
            metrics = ['Safety', 'Efficiency', 'Weather Tolerance', 'Charging Optimization']
            primary_route = routes[0]  # Use primary route
            
            safety = primary_route['safety_score']
            efficiency = primary_route['efficiency_score']
            weather_tolerance = 10 - np.mean([w['overall_score'] for w in weather_scores])
            charging_opt = 10 - len(primary_route['charging_stops']) * 2  # Penalize more stops
            
            values = [safety, efficiency, weather_tolerance, charging_opt]
            
            angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
            values += values[:1]  # Complete the circle
            angles += angles[:1]
            
            axes[0, 0].plot(angles, values, 'o-', linewidth=2, color='blue', alpha=0.7)
            axes[0, 0].fill(angles, values, alpha=0.25, color='blue')
            axes[0, 0].set_xticks(angles[:-1])
            axes[0, 0].set_xticklabels(metrics)
            axes[0, 0].set_ylim(0, 10)
            axes[0, 0].set_title('System Performance Radar Chart')
            axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Weather sensitivity distribution
        if weather_scores:
            scores = [w['overall_score'] for w in weather_scores]
            axes[0, 1].hist(scores, bins=10, alpha=0.7, color='orange', edgecolor='black')
            axes[0, 1].axvline(np.mean(scores), color='red', linestyle='--', label=f'Mean: {np.mean(scores):.2f}')
            axes[0, 1].set_title('Weather Sensitivity Score Distribution')
            axes[0, 1].set_xlabel('Sensitivity Score (0-10)')
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].legend()
            axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Route comparison metrics
        if len(routes) > 1:
            route_names = [r.get('route_type', f'Route {i+1}') for i, r in enumerate(routes)]
            safety_scores = [r['safety_score'] for r in routes]
            efficiency_scores = [r['efficiency_score'] for r in routes]
            
            x = np.arange(len(route_names))
            width = 0.35
            
            axes[1, 0].bar(x - width/2, safety_scores, width, label='Safety', alpha=0.7, color='skyblue')
            axes[1, 0].bar(x + width/2, efficiency_scores, width, label='Efficiency', alpha=0.7, color='lightcoral')
            
            axes[1, 0].set_title('Route Comparison: Safety vs Efficiency')
            axes[1, 0].set_ylabel('Score (0-10)')
            axes[1, 0].set_xticks(x)
            axes[1, 0].set_xticklabels(route_names, rotation=45)
            axes[1, 0].legend()
            axes[1, 0].grid(True, alpha=0.3)
        
        # 4. System recommendations summary
        all_recommendations = []
        for route in routes:
            all_recommendations.extend(route.get('recommendations', []))
        
        if all_recommendations:
            rec_types = [rec.get('type', 'unknown') for rec in all_recommendations]
            rec_counts = pd.Series(rec_types).value_counts()
            
            axes[1, 1].bar(range(len(rec_counts)), rec_counts.values, 
                          color=['red', 'orange', 'yellow', 'green'][:len(rec_counts)], alpha=0.7)
            axes[1, 1].set_title('Recommendation Types Distribution')
            axes[1, 1].set_xlabel('Recommendation Type')
            axes[1, 1].set_ylabel('Count')
            axes[1, 1].set_xticks(range(len(rec_counts)))
            axes[1, 1].set_xticklabels(rec_counts.index, rotation=45)
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(f'{self.output_dir}/05_performance_metrics.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Generated: Performance Metrics Plot")
    
    def generate_summary_report(self, system: WeatherAwareRoutingSystem, routes: list, weather_scores: list):
        """Generate a comprehensive summary report."""
        report = {
            'timestamp': datetime.now().isoformat(),
            'system_info': {
                'dataset_records': len(system.dataset),
                'api_keys_configured': len([k for k in system.api_keys.values() if k]),
                'routes_generated': len(routes),
                'weather_analyses': len(weather_scores)
            },
            'dataset_statistics': system.get_dataset_statistics(),
            'route_summary': {
                'total_routes': len(routes),
                'avg_distance_km': float(np.mean([r.get('total_distance_km', 0) for r in routes])),
                'avg_duration_minutes': float(np.mean([r.get('weather_adjusted_duration_minutes', r.get('estimated_duration_minutes', 0)) for r in routes])),
                'avg_safety_score': float(np.mean([r.get('safety_score', 5) for r in routes])),
                'avg_efficiency_score': float(np.mean([r.get('efficiency_score', 5) for r in routes])),
                'total_charging_stops': sum(len(r.get('charging_stops', [])) for r in routes)
            },
            'weather_summary': {
                'avg_sensitivity_score': float(np.mean([w['overall_score'] for w in weather_scores])),
                'max_sensitivity_score': float(np.max([w['overall_score'] for w in weather_scores])),
                'severity_distribution': pd.Series([w['severity_level'] for w in weather_scores]).value_counts().to_dict(),
                'avg_range_reduction': float(np.mean([w['ev_impacts']['range_reduction_percent'] for w in weather_scores]))
            },
            'recommendations': {
                'total_recommendations': sum(len(r.get('recommendations', [])) for r in routes),
                'high_priority': sum(1 for r in routes for rec in r.get('recommendations', []) if rec.get('priority') == 'high'),
                'medium_priority': sum(1 for r in routes for rec in r.get('recommendations', []) if rec.get('priority') == 'medium'),
                'low_priority': sum(1 for r in routes for rec in r.get('recommendations', []) if rec.get('priority') == 'low')
            }
        }
        
        with open(f'{self.output_dir}/summary_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        print("✅ Generated: Summary Report (JSON)")
        return report

def main():
    """Main execution function with comprehensive plotting."""
    print("🚀 Starting Weather-Aware Routing System Execution with Plots")
    print("=" * 80)
    
    # Initialize system
    dataset_path = "data/Combined_Weather_Charger_Traffic.csv"
    system = WeatherAwareRoutingSystem(dataset_path)
    
    # Initialize visualizer
    visualizer = WeatherRoutingVisualizer("output")
    
    # Define test coordinates
    origins = [
        (48.4251, -123.3638),  # Victoria, BC
        (48.4300, -123.3600),  # Nearby location
        (48.4400, -123.3500)   # Another location
    ]
    destination = (48.4469, -123.3351)
    
    print(f"📍 Testing with {len(origins)} origin points")
    print(f"🎯 Destination: {destination}")
    
    # Collect data for analysis
    all_routes = []
    all_weather_scores = []
    all_weather_conditions = []
    all_charging_stops = []
    
    # Generate routes and collect data
    for i, origin in enumerate(origins):
        print(f"\n🔄 Processing Route {i+1}: {origin} → {destination}")
        
        # Generate route
        route = system.generate_weather_aware_route(origin, destination)
        all_routes.append(route)
        
        # Collect weather data
        weather_data = system.get_weather_data(origin[0], origin[1])
        weather_analysis = system.calculate_weather_sensitivity_score(weather_data)
        all_weather_scores.append(weather_analysis)
        all_weather_conditions.append(weather_analysis.get('weather_conditions', {}))
        
        # Collect charging stops
        all_charging_stops.extend(route['charging_stops'])
        
        print(f"   ✅ Route: {route['total_distance_km']:.2f} km, {route['weather_adjusted_duration_minutes']:.1f} min")
        print(f"   ✅ Weather Score: {weather_analysis['overall_score']:.2f}/10 ({weather_analysis['severity_level']})")
        print(f"   ✅ Charging Stops: {len(route['charging_stops'])}")
    
    # Generate route suggestions for UI
    print(f"\n🎨 Generating UI Route Suggestions...")
    suggestions = system.generate_route_suggestions(origins[0], destination, session_id="plot_demo")
    all_routes.extend(suggestions)
    
    print(f"   ✅ Generated {len(suggestions)} UI suggestions")
    
    # Generate all plots
    print(f"\n📊 Generating Comprehensive Visualizations...")
    
    # 1. Dataset Overview
    visualizer.plot_dataset_overview(system.dataset)
    
    # 2. Weather Analysis
    visualizer.plot_weather_analysis(all_weather_scores, all_weather_conditions)
    
    # 3. Route Analysis
    visualizer.plot_route_analysis(all_routes)
    
    # 4. Charging Analysis
    visualizer.plot_charging_analysis(all_charging_stops, system.dataset)
    
    # 5. Performance Metrics
    visualizer.plot_performance_metrics(all_routes, all_weather_scores)
    
    # Generate summary report
    print(f"\n📋 Generating Summary Report...")
    report = visualizer.generate_summary_report(system, all_routes, all_weather_scores)
    
    # Print summary
    print(f"\n" + "=" * 80)
    print("📈 EXECUTION SUMMARY")
    print("=" * 80)
    print(f"📁 Output Directory: {os.path.abspath('output')}")
    print(f"📊 Plots Generated: 5 comprehensive visualizations")
    print(f"📋 Report Generated: summary_report.json")
    print(f"🛣️  Routes Analyzed: {len(all_routes)}")
    print(f"🌤️  Weather Analyses: {len(all_weather_scores)}")
    print(f"🔌 Charging Stops: {len(all_charging_stops)}")
    print(f"📊 Dataset Records: {len(system.dataset)}")
    
    print(f"\n📊 Performance Metrics:")
    print(f"   Average Distance: {report['route_summary']['avg_distance_km']:.2f} km")
    print(f"   Average Duration: {report['route_summary']['avg_duration_minutes']:.1f} minutes")
    print(f"   Average Safety Score: {report['route_summary']['avg_safety_score']:.1f}/10")
    print(f"   Average Efficiency Score: {report['route_summary']['avg_efficiency_score']:.1f}/10")
    print(f"   Average Weather Sensitivity: {report['weather_summary']['avg_sensitivity_score']:.2f}/10")
    
    print(f"\n✅ All visualizations saved to 'output' folder!")
    print(f"🎉 Weather-Aware Routing System execution completed successfully!")

if __name__ == "__main__":
    main()
