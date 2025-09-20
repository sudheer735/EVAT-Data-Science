"""Machine learning models for the weather‑aware routing engine.

This module encapsulates the logic for training and using a K–means clustering
model to quantify weather severity, along with a random forest regression
model to predict baseline travel lengths.  Both models can be serialized
and later reused for inference, which is especially useful in a production
environment where retraining on every invocation would be inefficient.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Tuple, Dict

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import cross_val_score
import joblib


class WeatherSeverityModel:
    """A wrapper around a KMeans clustering model used to score weather severity.

    The model clusters weather observations based on temperature and
    precipitation features and assigns each cluster a severity score.  The
    score is derived from the distance of the cluster centroid from
    an empirically optimal operating temperature (21.5 °C) and the
    precipitation amount.  Higher scores indicate harsher driving
    conditions for electric vehicles.
    """

    def __init__(self, n_clusters: int = 3, random_state: int = 42):
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.scaler: StandardScaler | None = None
        self.kmeans: KMeans | None = None
        self.cluster_severity: Dict[int, float] | None = None

    def fit(self, weather_df: pd.DataFrame, feature_cols: list[str] | None = None) -> None:
        """Fit the KMeans model on the specified weather features and compute
        severity scores for each cluster.

        Parameters
        ----------
        weather_df : pd.DataFrame
            DataFrame containing the weather observations.  It must include
            temperature and precipitation columns.
        feature_cols : list[str], optional
            Names of the columns to use for clustering.  Defaults to
            [`"TAVG"`, `"TMAX"`, `"TMIN"`, `"PRCP"`].
        """
        if feature_cols is None:
            feature_cols = ["TAVG", "TMAX", "TMIN", "PRCP"]

        X = weather_df[feature_cols].copy()

        # Standardize features before clustering
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        # Fit KMeans
        # Many versions of scikit‑learn require an integer for n_init.  Using a
        # fixed number of initializations improves consistency across runs.  The
        # default of 10 is a reasonable compromise between performance and
        # computation time.
        self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=self.random_state, n_init=10)
        self.kmeans.fit(X_scaled)

        # Compute severity scores for each cluster
        centroids = self.kmeans.cluster_centers_
        # Inverse transform centroids back to original scale for interpretability
        centroids_original = self.scaler.inverse_transform(centroids)

        # Optimal temperature for EV range (21.5 °C)
        optimal_temp = 21.5
        # For each centroid compute deviation from optimal temperature and precipitation amount
        deviations = []
        for centroid in centroids_original:
            # centroid is [TAVG, TMAX, TMIN, PRCP] (assuming feature_cols order)
            avg_temp = centroid[feature_cols.index("TAVG")] if "TAVG" in feature_cols else centroid[0]
            prcp = centroid[feature_cols.index("PRCP")] if "PRCP" in feature_cols else centroid[-1]
            temp_deviation = abs(avg_temp - optimal_temp)
            deviations.append((temp_deviation, prcp))

        # Normalize deviations to [0,1] scale
        temp_devs = np.array([d[0] for d in deviations])
        prcp_vals = np.array([d[1] for d in deviations])
        # Add small epsilon to avoid division by zero
        temp_norm = (temp_devs - temp_devs.min()) / (temp_devs.max() - temp_devs.min() + 1e-6)
        prcp_norm = (prcp_vals - prcp_vals.min()) / (prcp_vals.max() - prcp_vals.min() + 1e-6)

        # Combined severity: weighted average of temperature and precipitation deviations
        # Temperature has a larger impact on EV range than precipitation, so weight it higher.
        combined = 0.7 * temp_norm + 0.3 * prcp_norm

        # Normalize combined severity to [0,1]
        combined_norm = (combined - combined.min()) / (combined.max() - combined.min() + 1e-6)

        # Map each cluster index to its severity score
        self.cluster_severity = {cluster_idx: float(score) for cluster_idx, score in enumerate(combined_norm)}

    def predict_cluster(self, weather_array: np.ndarray) -> np.ndarray:
        """Predict the cluster index for one or more weather observations.

        Parameters
        ----------
        weather_array : np.ndarray
            2D array of shape (n_samples, n_features) containing weather features in
            the same order used during fitting.

        Returns
        -------
        np.ndarray
            Array of cluster indices.
        """
        if self.scaler is None or self.kmeans is None:
            raise RuntimeError("Model has not been fitted.")
        X_scaled = self.scaler.transform(weather_array)
        return self.kmeans.predict(X_scaled)

    def score_weather(self, weather_array: np.ndarray) -> np.ndarray:
        """Compute the severity score for weather observations.

        Parameters
        ----------
        weather_array : np.ndarray
            2D array of shape (n_samples, n_features) containing weather features in
            the same order used during fitting.

        Returns
        -------
        np.ndarray
            The severity score (between 0 and 1) for each observation.
        """
        cluster_indices = self.predict_cluster(weather_array)
        if self.cluster_severity is None:
            raise RuntimeError("Severity scores have not been computed.")
        return np.array([self.cluster_severity[idx] for idx in cluster_indices])

    def save(self, filepath: str) -> None:
        """Serialize the model to a file using joblib.

        Parameters
        ----------
        filepath : str
            Path where the model will be saved.
        """
        Path(os.path.dirname(filepath)).mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "scaler": self.scaler,
            "kmeans": self.kmeans,
            "cluster_severity": self.cluster_severity,
            "n_clusters": self.n_clusters,
            "random_state": self.random_state,
        }, filepath)

    @classmethod
    def load(cls, filepath: str) -> "WeatherSeverityModel":
        """Load a previously saved model from disk.

        Parameters
        ----------
        filepath : str
            Path to the saved model file.

        Returns
        -------
        WeatherSeverityModel
            The reconstructed model instance.
        """
        obj = joblib.load(filepath)
        model = cls(n_clusters=obj.get("n_clusters", 3), random_state=obj.get("random_state", 42))
        model.scaler = obj["scaler"]
        model.kmeans = obj["kmeans"]
        model.cluster_severity = obj["cluster_severity"]
        return model


class RouteLengthModel:
    """Wrapper around a random forest regressor for predicting route length.

    The model learns to estimate baseline travel lengths from the cleaned,
    encoded features of the combined dataset.  It exposes methods to
    train, predict, evaluate and persist the model.
    """

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.regressor: RandomForestRegressor | None = None

    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the random forest regressor.

        Parameters
        ----------
        X : pd.DataFrame
            Feature matrix.
        y : pd.Series
            Target variable (route length).
        """
        self.regressor = RandomForestRegressor(n_estimators=200, random_state=self.random_state)
        self.regressor.fit(X, y)

    def evaluate(self, X: pd.DataFrame, y: pd.Series, cv: int = 5) -> float:
        """Evaluate the model using cross‑validation and return the average R² score.

        Parameters
        ----------
        X : pd.DataFrame
            Feature matrix.
        y : pd.Series
            Target variable.
        cv : int, optional
            Number of cross‑validation folds.  Defaults to 5.

        Returns
        -------
        float
            Mean cross‑validated R² score.
        """
        if self.regressor is None:
            # If not yet fitted, create a new regressor for evaluation
            model = RandomForestRegressor(n_estimators=200, random_state=self.random_state)
        else:
            model = self.regressor
        scores = cross_val_score(model, X, y, cv=cv, scoring="r2")
        return float(np.mean(scores))

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Predict route lengths for the given features.

        Parameters
        ----------
        X : pd.DataFrame
            Feature matrix.

        Returns
        -------
        np.ndarray
            Predicted route lengths.
        """
        if self.regressor is None:
            raise RuntimeError("Model has not been fitted.")
        return self.regressor.predict(X)

    def save(self, filepath: str) -> None:
        """Persist the random forest model to disk using joblib.

        Parameters
        ----------
        filepath : str
            Path where the model file will be written.
        """
        Path(os.path.dirname(filepath)).mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "regressor": self.regressor,
            "random_state": self.random_state,
        }, filepath)

    @classmethod
    def load(cls, filepath: str) -> "RouteLengthModel":
        """Load a random forest model from disk.

        Parameters
        ----------
        filepath : str
            Path to the saved model file.

        Returns
        -------
        RouteLengthModel
            The restored model instance.
        """
        obj = joblib.load(filepath)
        model = cls(random_state=obj.get("random_state", 42))
        model.regressor = obj["regressor"]
        return model