"""
Demo script for the Weather-Aware EV Routing Streamlit UI
This script demonstrates how to use the Streamlit web interface
"""

import subprocess
import sys
import os
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if all required dependencies are installed."""
    print("Checking dependencies...")
    
    required_packages = [
        'streamlit',
        'plotly',
        'folium',
        'streamlit_folium',
        'pandas',
        'numpy',
        'requests',
        'pyyaml'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install -r requirements.txt")
        return False
    
    return True

def check_files():
    """Check if all required files exist."""
    print("\nChecking required files...")
    
    required_files = [
        'streamlit_app.py',
        'requirements.txt',
        '.streamlit/config.toml',
        'config/api_keys.yaml',
        'data/Combined_Weather_Charger_Traffic.csv'
    ]
    
    missing_files = []
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path}")
            missing_files.append(file_path)
    
    if missing_files:
        print(f"\nMissing files: {', '.join(missing_files)}")
        return False
    
    return True

def start_streamlit():
    """Start the Streamlit application."""
    print("\nStarting Streamlit application...")
    print("The web interface will open in your browser at http://localhost:8501")
    print("Press Ctrl+C to stop the application")
    print("\n" + "="*60)
    
    try:
        # Start Streamlit
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run', 'streamlit_app.py',
            '--server.port', '8501',
            '--server.address', 'localhost'
        ])
    except KeyboardInterrupt:
        print("\n\nApplication stopped by user.")
    except Exception as e:
        print(f"\nError starting Streamlit: {e}")

def show_usage_guide():
    """Show a usage guide for the Streamlit UI."""
    print("\n" + "="*60)
    print("WEATHER-AWARE EV ROUTING - STREAMLIT UI USAGE GUIDE")
    print("="*60)
    
    print("""
🚗 ROUTE PLANNING:
1. Navigate to the 'Route Planning' page
2. Enter your origin and destination coordinates
3. Configure your vehicle specifications:
   - Range (km): Your EV's maximum range
   - Charging Speed (kW): How fast your EV can charge
   - Battery Capacity (kWh): Your EV's battery size
   - Efficiency (Wh/km): Energy consumption per kilometer
4. Set your preferences:
   - Max Weather Tolerance: How much weather impact you can handle (1-10)
   - Prefer Fast Charging: Whether to prioritize fast charging stations
   - Max Charging Stops: Maximum number of charging stops allowed
   - Safety Priority: How important safety is (low/medium/high)
5. Click 'Plan Route' to generate your weather-aware route
6. View the interactive map and route details

🌤️ WEATHER ANALYSIS:
1. Go to the 'Weather Analysis' page
2. Enter the latitude and longitude of your desired location
3. Click 'Get Weather Analysis' to retrieve current weather data
4. Review the weather sensitivity analysis and recommendations
5. Check the weather sensitivity breakdown chart

🔌 CHARGING STATIONS:
1. Visit the 'Charging Stations' page
2. View the interactive map of all available charging stations
3. Use filters to find stations by type or cost
4. Review station statistics and coverage information

📊 SYSTEM STATUS:
1. Check the 'System Status' page for system health
2. View dataset statistics and recent route history
3. Monitor system performance and error status

ℹ️ ABOUT:
1. Visit the 'About' page for detailed information about the system
2. Learn about features, technology stack, and use cases
3. Get support and troubleshooting information
""")

def main():
    """Main demo function."""
    print("="*60)
    print("WEATHER-AWARE EV ROUTING - STREAMLIT UI DEMO")
    print("="*60)
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Please install missing dependencies first.")
        print("Run: pip install -r requirements.txt")
        return
    
    # Check files
    if not check_files():
        print("\n❌ Please ensure all required files are present.")
        return
    
    print("\n✅ All checks passed!")
    
    # Show usage guide
    show_usage_guide()
    
    # Ask user if they want to start the app
    print("\n" + "="*60)
    response = input("Do you want to start the Streamlit application now? (y/n): ").lower().strip()
    
    if response in ['y', 'yes']:
        start_streamlit()
    else:
        print("\nTo start the application later, run:")
        print("  streamlit run streamlit_app.py")
        print("  or")
        print("  run_streamlit.bat (Windows)")
        print("  ./run_streamlit.sh (Linux/Mac)")
        print("\nThe application will be available at http://localhost:8501")

if __name__ == "__main__":
    main()
