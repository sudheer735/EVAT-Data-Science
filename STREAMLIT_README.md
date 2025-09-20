# Weather-Aware EV Routing - Streamlit Web UI

A comprehensive web interface for the Weather-Aware Electric Vehicle Routing System built with Streamlit.

## Features

### 🚗 Route Planning
- Interactive route planning with origin and destination input
- Vehicle specification configuration (range, charging speed, battery capacity, efficiency)
- User preference settings (weather tolerance, charging preferences, safety priority)
- Real-time route generation with weather-aware adjustments
- Interactive map visualization with route and charging stops

### 🌤️ Weather Analysis
- Real-time weather data for any location
- Weather sensitivity scoring and analysis
- Visual weather condition breakdown
- Weather-based recommendations and alerts
- Interactive weather charts and graphs

### 🔌 Charging Stations
- Comprehensive charging station database
- Interactive map showing all available stations
- Station filtering by type and cost
- Station statistics and coverage analysis
- Real-time station data integration

### 📊 System Status
- System health monitoring
- Dataset statistics and information
- Recent route history
- Performance metrics
- Error monitoring and diagnostics

## Installation

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**
   
   **Windows:**
   ```bash
   run_streamlit.bat
   ```
   
   **Linux/Mac:**
   ```bash
   ./run_streamlit.sh
   ```
   
   **Manual:**
   ```bash
   streamlit run streamlit_app.py
   ```

3. **Access the Web Interface**
   - Open your browser and go to `http://localhost:8501`
   - The application will automatically load the weather-aware routing system

## Usage

### Route Planning
1. Navigate to the "Route Planning" page
2. Enter your origin and destination coordinates
3. Configure your vehicle specifications
4. Set your preferences for weather tolerance and charging
5. Click "Plan Route" to generate your weather-aware route
6. View the interactive map and route details

### Weather Analysis
1. Go to the "Weather Analysis" page
2. Enter the latitude and longitude of your desired location
3. Click "Get Weather Analysis" to retrieve current weather data
4. Review the weather sensitivity analysis and recommendations

### Charging Stations
1. Visit the "Charging Stations" page
2. View the interactive map of all available charging stations
3. Use filters to find stations by type or cost
4. Review station statistics and coverage information

### System Status
1. Check the "System Status" page for system health
2. View dataset statistics and recent route history
3. Monitor system performance and error status

## Configuration

### API Keys
Make sure your API keys are properly configured in `config/api_keys.yaml`:
- OpenWeatherMap API key for weather data
- OpenRouteService API key for routing
- Other service API keys as needed

### Dataset
Ensure your dataset file is available at:
- `data/Combined_Weather_Charger_Traffic.csv`
- Or update the path in the application code

## Customization

### Themes
Modify the theme in `.streamlit/config.toml`:
```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"
```

### Styling
Custom CSS can be added to the `streamlit_app.py` file in the `st.markdown()` section.

## Troubleshooting

### Common Issues

1. **Import Errors**
   - Ensure all dependencies are installed: `pip install -r requirements.txt`
   - Check that the `src` directory is in the Python path

2. **API Errors**
   - Verify API keys are correctly configured
   - Check internet connectivity
   - Ensure API quotas haven't been exceeded

3. **Dataset Errors**
   - Verify the dataset file exists and is accessible
   - Check file permissions
   - Ensure the dataset has the required columns

4. **Map Display Issues**
   - Check that Folium and streamlit-folium are installed
   - Verify internet connectivity for map tiles
   - Try refreshing the page

### Performance Issues

1. **Slow Loading**
   - The system uses caching to improve performance
   - First load may be slower due to initialization
   - Consider reducing dataset size for development

2. **Memory Usage**
   - Large datasets may consume significant memory
   - Consider using data sampling for development
   - Monitor system resources

## Development

### Adding New Features
1. Create new functions in the main `streamlit_app.py` file
2. Add new pages to the sidebar navigation
3. Implement proper error handling and user feedback
4. Test with different datasets and configurations

### Extending the UI
1. Add new visualization components using Plotly or Folium
2. Implement additional data filtering and analysis features
3. Create custom components for specific use cases
4. Add export functionality for routes and data

## Support

For technical support or feature requests:
1. Check the system status page for error information
2. Review the console output for detailed error messages
3. Verify all dependencies and configurations
4. Consult the main project documentation

## License

This project is licensed under the MIT License. See the main project README for details.
