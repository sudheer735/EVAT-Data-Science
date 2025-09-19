"""Driver script for the Weather‑Aware Routing project.

Running this script will load and clean the data, perform a brief
exploratory data analysis, train the K–means and random forest models, and
then demonstrate how to use the routing engine to obtain weather‑adjusted
route recommendations.  The trained models and generated plots are saved
to disk for later reuse.
"""

from __future__ import annotations

import os
from pathlib import Path
import pandas as pd

# When running this script directly, Python does not treat the directory as a package.
# To allow absolute imports from modules in the same folder, append the parent
# directory of this file to sys.path.  This makes `data_loader` and others
# discoverable when the script is executed via `python main.py`.
import sys
from pathlib import Path
current_dir = Path(__file__).resolve().parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from data_loader import load_combined_dataset, clean_combined_dataset, load_weather_dataset
from eda import describe_dataframe, correlation_plot, pairwise_scatter
from model import WeatherSeverityModel, RouteLengthModel
from engine import RoutingEngine


def main() -> None:
    # Set up directories
    artifacts_dir = Path("artifacts")
    plots_dir = Path("plots")
    artifacts_dir.mkdir(exist_ok=True)
    plots_dir.mkdir(exist_ok=True)

    # File paths (assume CSVs are one level up in the repository root)
    # Determine dataset paths relative to this script's directory.  Using
    # absolute paths prevents FileNotFoundError when the current working
    # directory differs from the repository root.
    data_dir = current_dir.parent  # parent of the script directory
    combined_path = data_dir / "Combined_Weather_Charger_Traffic.csv"
    weather_path = data_dir / "weather_data.csv"

    # 1. Load data
    combined_df = load_combined_dataset(combined_path)
    weather_df = load_weather_dataset(weather_path)

    # 2. Clean combined data and obtain processed features
    df_clean, X_df, preprocessor = clean_combined_dataset(combined_df)

    # 3. Exploratory Data Analysis
    print("Combined dataset descriptive statistics:\n", describe_dataframe(df_clean))
    correlation_plot(df_clean, plots_dir / "combined_correlation.png", title="Combined Data Correlation Heatmap")

    # 4. Train weather severity model
    weather_model = WeatherSeverityModel(n_clusters=3, random_state=42)
    weather_model.fit(weather_df)

    # Optional: visualize clusters in weather data
    # Assign cluster labels for plotting
    weather_features = weather_df[["TAVG", "TMAX", "TMIN", "PRCP"]].values
    clusters = weather_model.predict_cluster(weather_features)
    weather_df_plot = weather_df.copy()
    weather_df_plot["cluster"] = clusters
    pairwise_scatter(weather_df_plot[["TAVG", "TMAX", "TMIN", "PRCP", "cluster"]], hue="cluster",
                     output_path=str(plots_dir / "weather_clusters.png"), sample_frac=1.0)

    # 5. Train random forest model to predict route lengths
    target = df_clean["Traffic_Length"]
    route_model = RouteLengthModel(random_state=42)
    route_model.fit(X_df, target)

    # Evaluate and print cross‑validated R^2
    r2_score = route_model.evaluate(X_df, target, cv=min(5, len(X_df)))
    print(f"Cross‑validated R^2 score for route length model: {r2_score:.3f}")

    # 6. Save models
    weather_model_path = artifacts_dir / "weather_severity_model.pkl"
    route_model_path = artifacts_dir / "route_length_model.pkl"
    weather_model.save(str(weather_model_path))
    route_model.save(str(route_model_path))

    # 7. Demonstrate routing engine
    engine = RoutingEngine(df_raw=df_clean, preprocessor=preprocessor,
                           weather_model=weather_model, route_model=route_model, severity_weight=0.3)

    # Use a sample current weather (e.g., mean of the weather dataset)
    sample_weather = {
        "TAVG": float(weather_df["TAVG"].mean()),
        "TMAX": float(weather_df["TMAX"].mean()),
        "TMIN": float(weather_df["TMIN"].mean()),
        "PRCP": float(weather_df["PRCP"].mean()),
    }
    ranked_routes = engine.rank_routes(sample_weather)
    print("Top 5 route recommendations under sample weather conditions:")
    print(ranked_routes.head())

    best_route = engine.get_best_route(sample_weather)
    print("Best route suggestion:\n", best_route)


if __name__ == "__main__":
    main()