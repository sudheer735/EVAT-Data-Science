"""
Test script for the Streamlit Weather-Aware Routing UI
"""

import sys
import os
import subprocess
import time
import requests
from pathlib import Path

def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    
    try:
        import streamlit as st
        print("✅ Streamlit imported successfully")
    except ImportError as e:
        print(f"❌ Streamlit import failed: {e}")
        return False
    
    try:
        import plotly.express as px
        import plotly.graph_objects as go
        print("✅ Plotly imported successfully")
    except ImportError as e:
        print(f"❌ Plotly import failed: {e}")
        return False
    
    try:
        import folium
        print("✅ Folium imported successfully")
    except ImportError as e:
        print(f"❌ Folium import failed: {e}")
        return False
    
    try:
        from streamlit_folium import st_folium
        print("✅ streamlit-folium imported successfully")
    except ImportError as e:
        print(f"❌ streamlit-folium import failed: {e}")
        return False
    
    return True

def test_src_imports():
    """Test that the src modules can be imported."""
    print("\nTesting src module imports...")
    
    # Add src to path
    sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
    
    try:
        from weather_aware_routing import WeatherAwareRoutingSystem
        print("✅ WeatherAwareRoutingSystem imported successfully")
    except ImportError as e:
        print(f"❌ WeatherAwareRoutingSystem import failed: {e}")
        return False
    
    try:
        from enhanced_api_integration import EnhancedAPIIntegration
        print("✅ EnhancedAPIIntegration imported successfully")
    except ImportError as e:
        print(f"❌ EnhancedAPIIntegration import failed: {e}")
        return False
    
    try:
        from weather_sensitivity_scoring import WeatherSensitivityScorer
        print("✅ WeatherSensitivityScorer imported successfully")
    except ImportError as e:
        print(f"❌ WeatherSensitivityScorer import failed: {e}")
        return False
    
    try:
        from dynamic_routing_engine import DynamicRoutingEngine
        print("✅ DynamicRoutingEngine imported successfully")
    except ImportError as e:
        print(f"❌ DynamicRoutingEngine import failed: {e}")
        return False
    
    try:
        from realtime_ui_integration import RealTimeUIIntegration
        print("✅ RealTimeUIIntegration imported successfully")
    except ImportError as e:
        print(f"❌ RealTimeUIIntegration import failed: {e}")
        return False
    
    return True

def test_dataset_access():
    """Test that the dataset can be accessed."""
    print("\nTesting dataset access...")
    
    dataset_paths = [
        "data/Combined_Weather_Charger_Traffic.csv",
        "weather_aware_routing_final/data/Combined_Weather_Charger_Traffic.csv"
    ]
    
    for path in dataset_paths:
        if os.path.exists(path):
            print(f"✅ Dataset found at: {path}")
            try:
                import pandas as pd
                df = pd.read_csv(path)
                print(f"✅ Dataset loaded successfully: {len(df)} rows, {len(df.columns)} columns")
                return True
            except Exception as e:
                print(f"❌ Error loading dataset: {e}")
                return False
    
    print("❌ No dataset found in expected locations")
    return False

def test_streamlit_app():
    """Test that the Streamlit app can be started."""
    print("\nTesting Streamlit app...")
    
    if not os.path.exists("streamlit_app.py"):
        print("❌ streamlit_app.py not found")
        return False
    
    print("✅ streamlit_app.py found")
    
    # Test syntax by importing the module
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("streamlit_app", "streamlit_app.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        print("✅ streamlit_app.py syntax is valid")
        return True
    except Exception as e:
        print(f"❌ streamlit_app.py syntax error: {e}")
        return False

def test_config_files():
    """Test that configuration files exist."""
    print("\nTesting configuration files...")
    
    config_files = [
        ".streamlit/config.toml",
        "config/api_keys.yaml",
        "requirements.txt"
    ]
    
    all_exist = True
    for file in config_files:
        if os.path.exists(file):
            print(f"✅ {file} found")
        else:
            print(f"❌ {file} not found")
            all_exist = False
    
    return all_exist

def main():
    """Run all tests."""
    print("=" * 60)
    print("Weather-Aware EV Routing - Streamlit UI Test")
    print("=" * 60)
    
    tests = [
        ("Import Tests", test_imports),
        ("Src Module Tests", test_src_imports),
        ("Dataset Access", test_dataset_access),
        ("Streamlit App", test_streamlit_app),
        ("Config Files", test_config_files)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        print("-" * 40)
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "=" * 60)
    print("Test Results Summary:")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 All tests passed! The Streamlit UI should work correctly.")
        print("\nTo start the app, run:")
        print("  streamlit run streamlit_app.py")
        print("  or")
        print("  run_streamlit.bat (Windows)")
        print("  ./run_streamlit.sh (Linux/Mac)")
    else:
        print("❌ Some tests failed. Please fix the issues before running the app.")
        print("\nCommon fixes:")
        print("1. Install missing dependencies: pip install -r requirements.txt")
        print("2. Check that the dataset file exists")
        print("3. Verify API keys are configured")
        print("4. Ensure all src modules are present")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
