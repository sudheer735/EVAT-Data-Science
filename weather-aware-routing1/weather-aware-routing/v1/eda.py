"""Exploratory data analysis utilities.

This module contains functions that generate summary statistics, compute
correlation matrices and save visualizations to disk.  While a full EDA
typically involves interactive notebooks and rich reports, the routines
provided here focus on concise and informative outputs that can run
quickly on the supplied datasets.  They are intended to be called from
`main.py` but can also be imported individually.
"""

from __future__ import annotations

import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def describe_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return a descriptive statistics summary of the DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame to describe.

    Returns
    -------
    pd.DataFrame
        The descriptive statistics, including numeric and object columns.
    """
    return df.describe(include="all").transpose()


def correlation_plot(df: pd.DataFrame, output_path: str, title: str = "Correlation heatmap") -> None:
    """Compute and save a correlation heatmap.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame whose numeric columns will be correlated.
    output_path : str
        Path (including filename) where the PNG image will be saved.
    title : str, optional
        Title for the plot.  Defaults to "Correlation heatmap".
    """
    # Select only numeric columns
    numeric_df = df.select_dtypes(include=["number"])
    corr = numeric_df.corr()
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", cbar=True)
    plt.title(title)
    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close()


def pairwise_scatter(df: pd.DataFrame, hue: str, output_path: str, sample_frac: float = 1.0) -> None:
    """Create a pairwise scatterplot matrix coloured by the provided hue column.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame containing the numeric columns and a categorical `hue` column.
    hue : str
        The column name used for colouring the scatter plots.
    output_path : str
        Path to save the PNG file.
    sample_frac : float, optional
        Fraction of rows to sample for plotting if the data is large.  Defaults to 1.0
        (plot all rows).
    """
    # Downsample to reduce plotting time if necessary
    if sample_frac < 1.0 and sample_frac > 0:
        df_plot = df.sample(frac=sample_frac, random_state=42)
    else:
        df_plot = df
    plt.figure(figsize=(10, 8))
    sns.pairplot(df_plot, hue=hue, diag_kind="hist")
    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close()