#!/bin/bash

echo "Starting Weather-Aware EV Routing System..."
echo ""
echo "Make sure you have installed all dependencies:"
echo "pip install -r requirements.txt"
echo ""
echo "Starting Streamlit app..."

streamlit run streamlit_app.py --server.port 8501 --server.address localhost
