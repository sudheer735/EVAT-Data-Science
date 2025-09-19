from __future__ import annotations
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


def _ensure_dir(p: Path):
    p.parent.mkdir(parents=True, exist_ok=True)


def plot_severity_hist(severity_scores: np.ndarray, save_path: Path, title: str = "Weather Severity Distribution"):
    _ensure_dir(save_path)
    plt.figure(figsize=(7,4.5))
    plt.hist(severity_scores, bins=20)
    plt.title(title)
    plt.xlabel("Severity score")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()


def plot_actual_vs_pred(y_true: np.ndarray, y_pred: np.ndarray, save_path: Path, title: str = "Actual vs Predicted"):
    _ensure_dir(save_path)
    plt.figure(figsize=(5.5,5.5))
    plt.scatter(y_pred, y_true, alpha=0.8)
    lims = [min(y_true.min(), y_pred.min()), max(y_true.max(), y_pred.max())]
    plt.plot(lims, lims, linestyle="--")
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()


def plot_residuals(y_true: np.ndarray, y_pred: np.ndarray, save_path: Path, title: str = "Residuals vs Predicted"):
    _ensure_dir(save_path)
    residuals = y_true - y_pred
    plt.figure(figsize=(6,4.5))
    plt.scatter(y_pred, residuals, alpha=0.8)
    plt.axhline(0.0, linestyle="--")
    plt.xlabel("Predicted")
    plt.ylabel("Residual (Actual − Predicted)")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()


def plot_route_rankings(df_rank: pd.DataFrame, scenario_cols: list[str], id_col: str, save_path: Path,
                        title: str = "Route Rankings by Scenario", top_n: int = 5):
    """
    df_rank: DataFrame with [id_col, scenario1, scenario2, ...] (adjusted lengths)
    scenario_cols: list of column names for scenarios (values = adjusted length)
    """
    _ensure_dir(save_path)
    # sort by first scenario for consistent order
    order = df_rank.sort_values(scenario_cols[0]).head(top_n)
    ind = np.arange(len(order))
    width = 0.8 / len(scenario_cols)

    plt.figure(figsize=(10,5))
    for i, col in enumerate(scenario_cols):
        plt.bar(ind + i*width, order[col].to_numpy(), width=width, label=col)
    plt.xticks(ind + width*(len(scenario_cols)-1)/2, order[id_col].astype(str), rotation=45, ha="right")
    plt.ylabel("Adjusted length")
    plt.title(title)
    plt.legend()
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()
def plot_from_to_scores(df_top: pd.DataFrame, save_path: Path, title: str = "From→To Candidate Scores"):
    _ensure_dir(save_path)
    plt.figure(figsize=(10,5))
    plt.bar(df_top["label"].astype(str), df_top["score"], width=0.55)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Score (0–100)")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()
