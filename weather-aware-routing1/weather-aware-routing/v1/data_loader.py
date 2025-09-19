"""Data loading and preprocessing utilities for the Weather‑Aware Routing project.

This module defines helper functions to load the three supplied datasets,
clean them and convert categorical fields into machine friendly numeric
representations.  It relies on `pandas` for data manipulation and exposes
functions that return clean `DataFrame` objects ready for analysis and
modeling.

The combined dataset includes information about charging infrastructure,
traffic and weather variables; this module normalizes fee strings,
reformats time limits and fills missing values.  Similarly, the
weather dataset is loaded for unsupervised clustering.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


def load_combined_dataset(csv_path: str) -> pd.DataFrame:
    """Load the merged weather–charger–traffic dataset.

    Parameters
    ----------
    csv_path : str
        Path to the ``Combined_Weather_Charger_Traffic.csv`` file.

    Returns
    -------
    pd.DataFrame
        A DataFrame containing the raw combined data.
    """
    df = pd.read_csv(csv_path)
    return df


def clean_combined_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, ColumnTransformer]:
    """Clean and preprocess the combined dataset for modeling.

    This function performs several transformations:

    - Parses the `RatePerHour` column into a numeric cost per hour.  Strings such
      as ``"Free"`` or ``"Regular parking fees apply."`` are mapped to zero.
    - Converts the ``MaxTime`` column into a numeric value representing the
      number of hours allowed to park, if present.
    - Encodes categorical columns using one‑hot encoding while imputing missing
      values.
    - Scales numerical columns using a standard scaler.

    The processed features are returned alongside the original clean DataFrame
    and the fitted preprocessor pipeline for later reuse.

    Parameters
    ----------
    df : pd.DataFrame
        The raw combined dataset.

    Returns
    -------
    tuple[pd.DataFrame, pd.DataFrame, ColumnTransformer]
        A tuple containing:

        - The cleaned DataFrame with parsed numeric columns but without any
          encoding or scaling.
        - The transformed feature matrix (as a DataFrame with numeric data).
        - The fitted preprocessing transformer, which can be reused on new data.
    """
    df = df.copy()

    # Normalize RatePerHour: convert different fee strings to numeric values.
    def _parse_rate(rate: str) -> float:
        if pd.isnull(rate):
            return np.nan
        rate = rate.strip()
        if rate.lower() in {"free", "regular parking fees apply."}:
            return 0.0
        # Remove currency symbols and whitespace
        rate_clean = rate.replace("$", "").replace(",", "").strip()
        try:
            return float(rate_clean)
        except ValueError:
            return np.nan

    df["RatePerHour_num"] = df["RatePerHour"].apply(_parse_rate)

    # Parse MaxTime: assume values like "2 hr limit" or "1 hour" -> extract number of hours
    def _parse_maxtime(time_str: str) -> float:
        if pd.isnull(time_str):
            return np.nan
        time_str = time_str.lower().strip()
        # Extract the first numeric value
        import re
        match = re.search(r"([0-9]+(\.[0-9]+)?)", time_str)
        if match:
            return float(match.group(1))
        return np.nan

    df["MaxTime_num"] = df["MaxTime"].apply(_parse_maxtime)

    # Drop original string columns that have been parsed
    df_clean = df.drop(columns=["RatePerHour", "MaxTime"])

    # Identify categorical and numeric columns
    categorical_cols = ["Traffic_Label", "Traffic_Direction", "InfrastructureID"]
    numeric_cols = [c for c in df_clean.columns if c not in categorical_cols + ["RatePerHour_num", "MaxTime_num"]]
    # Add the parsed numeric columns to numeric list
    numeric_cols.extend(["RatePerHour_num", "MaxTime_num"])

    # Separate features (X) and target (y) when training; here we just return all features.
    # Define preprocessing: impute missing numeric values with median and scale; one‑hot encode categorical variables.
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_cols),
            ("cat", categorical_transformer, categorical_cols),
        ]
    )

    # Fit and transform
    X_transformed = preprocessor.fit_transform(df_clean)

    # Convert the transformed matrix back to a DataFrame with column names
    # Extract one‑hot encoded column names
    cat_feature_names = preprocessor.named_transformers_["cat"]["onehot"].get_feature_names_out(categorical_cols)
    all_feature_names = numeric_cols + list(cat_feature_names)
    X_df = pd.DataFrame(X_transformed.toarray() if hasattr(X_transformed, "toarray") else X_transformed,
                        columns=all_feature_names)
    return df_clean, X_df, preprocessor


def load_weather_dataset(csv_path: str) -> pd.DataFrame:
    """Load the standalone weather dataset for clustering.

    Parameters
    ----------
    csv_path : str
        Path to the ``weather_data.csv`` file.

    Returns
    -------
    pd.DataFrame
        DataFrame containing the weather observations.
    """
    return pd.read_csv(csv_path)