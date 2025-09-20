"""Dynamic routing engine incorporating weather‑dependent adjustments.

The `RoutingEngine` class ties together the data preprocessing pipeline,
the weather severity model and the random forest regressor to produce
real‑time route suggestions.  Given the current weather conditions, the
engine ranks available charging locations by their predicted travel
time adjusted for weather severity.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from typing import Dict, Any

# Avoid relative imports when executing as a script.  Import directly from
# sibling modules in the same directory.  When this module is part of a
# package, Python’s normal import resolution will handle it.
from model import WeatherSeverityModel, RouteLengthModel
from data_loader import clean_combined_dataset


class RoutingEngine:
    """Weather‑aware routing engine.

    Parameters
    ----------
    df_raw : pd.DataFrame
        The cleaned DataFrame returned by `data_loader.clean_combined_dataset`.  This
        DataFrame should include all parsed numeric columns (`RatePerHour_num`,
        `MaxTime_num`, etc.) and original features but not encoded or scaled.
    preprocessor : ColumnTransformer
        The preprocessing pipeline returned by `clean_combined_dataset`.
    weather_model : WeatherSeverityModel
        A trained weather severity model.
    route_model : RouteLengthModel
        A trained random forest model predicting baseline route lengths.
    severity_weight : float, optional
        Scaling factor applied to the weather severity score when adjusting
        travel times.  Defaults to 0.3 (i.e. a maximum 30% increase for the
        harshest weather).
    """

    def __init__(
        self,
        df_raw: pd.DataFrame,
        preprocessor,
        weather_model: WeatherSeverityModel,
        route_model: RouteLengthModel,
        severity_weight: float = 0.3,
    ):
        self.df_raw = df_raw
        self.preprocessor = preprocessor
        self.weather_model = weather_model
        self.route_model = route_model
        self.severity_weight = severity_weight

    def _prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply the preprocessor to a DataFrame of raw features.

        Returns
        -------
        pd.DataFrame
            Transformed feature matrix.
        """
        X_transformed = self.preprocessor.transform(df)
        # Extract one‑hot encoded feature names
        cat_feature_names = self.preprocessor.named_transformers_["cat"]["onehot"].get_feature_names_out(
            self.preprocessor.transformers_[1][2]
        )
        numeric_cols = self.preprocessor.transformers_[0][2]
        all_feature_names = list(numeric_cols) + list(cat_feature_names)
        return pd.DataFrame(
            X_transformed.toarray() if hasattr(X_transformed, "toarray") else X_transformed,
            columns=all_feature_names,
        )

    def rank_routes(self, current_weather: Dict[str, Any]) -> pd.DataFrame:
        """Rank available routes under the supplied weather conditions.

        Parameters
        ----------
        current_weather : dict
            Dictionary containing keys corresponding to the weather features used
            by the weather severity model.  At minimum it should include
            `"TAVG"`, `"TMAX"`, `"TMIN"` and `"PRCP"`.

        Returns
        -------
        pd.DataFrame
            A DataFrame with one row per route sorted by adjusted travel time.
            Columns include the route identifier, predicted base length,
            weather severity score and the final adjusted length.
        """
        # Prepare a matrix with repeated weather observations matching the number of routes
        weather_features = ["TAVG", "TMAX", "TMIN", "PRCP"]
        # Ensure that all required keys are present; missing values use NaN
        weather_row = [current_weather.get(f, np.nan) for f in weather_features]
        weather_matrix = np.array([weather_row] * len(self.df_raw))

        # Compute severity scores for the current weather condition
        severity_scores = self.weather_model.score_weather(weather_matrix)

        # Predict baseline lengths for each route
        X_features = self._prepare_features(self.df_raw)
        base_lengths = self.route_model.predict(X_features)

        # Adjust base lengths based on severity scores
        adjusted_lengths = base_lengths * (1.0 + self.severity_weight * severity_scores)

        # Compile results into DataFrame
        results = self.df_raw[["InfrastructureID", "Latitude", "Longitude"]].copy()
        results["base_length"] = base_lengths
        results["severity_score"] = severity_scores
        results["adjusted_length"] = adjusted_lengths

        # Sort by adjusted length
        results_sorted = results.sort_values(by="adjusted_length").reset_index(drop=True)
        return results_sorted

    def get_best_route(self, current_weather: Dict[str, Any]) -> Dict[str, Any]:
        """Return the single best route under the supplied weather.

        Parameters
        ----------
        current_weather : dict
            Weather conditions used for scoring.

        Returns
        -------
        dict
            A dictionary containing details about the recommended route.
        """
        ranked = self.rank_routes(current_weather)
        best = ranked.iloc[0]
        # Convert to Python primitives for easy serialization
        return {
            "InfrastructureID": best["InfrastructureID"],
            "Latitude": float(best["Latitude"]),
            "Longitude": float(best["Longitude"]),
            "base_length": float(best["base_length"]),
            "severity_score": float(best["severity_score"]),
            "adjusted_length": float(best["adjusted_length"]),
        }