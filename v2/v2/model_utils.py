from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Dict, Any, Optional

from sklearn.mixture import GaussianMixture
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import RandomizedSearchCV, RepeatedKFold, LeaveOneOut, cross_validate, cross_val_predict
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, make_scorer
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, HistGradientBoostingRegressor, StackingRegressor
from sklearn.linear_model import RidgeCV, LassoCV
from scipy.stats import randint, uniform
import joblib


# -------------------------------
# Probabilistic weather severity
# -------------------------------
class ProbabilisticSeverity:
    """
    Weather severity from (TAVG, TMIN, TMAX, PRCP).

    1) Fit GaussianMixture with k=2..6 (BIC-based selection).
    2) Base stress = 0.75*|TAVG-21.5|/21.5 + 0.25*log1p(PRCP).
    3) Smooth by mixture responsibilities (emphasize clusters with larger stress).
    4) Fallback to a PCA-based Weather-Stress Index if GMM can’t fit (very tiny n).
    """
    def __init__(self, random_state: int = 42, verbose: bool = True) -> None:
        self.random_state = random_state
        self.verbose = verbose
        self.scaler_: Optional[StandardScaler] = None
        self.gmm_: Optional[GaussianMixture] = None
        self.pca_: Optional[PCA] = None
        self._debug_row_prints_left = 0

    def enable_row_debug(self, n_rows: int = 5):
        self._debug_row_prints_left = max(0, int(n_rows))

    def fit(self, df_weather: pd.DataFrame) -> "ProbabilisticSeverity":
        if self.verbose:
            print("[Severity] Fitting severity model… rows:", len(df_weather))
        X = df_weather[["TAVG","TMIN","TMAX","PRCP"]].astype(float).to_numpy()
        self.scaler_ = StandardScaler().fit(X)
        Xs = self.scaler_.transform(X)

        best = None
        for k in range(2, 7):
            try:
                gmm = GaussianMixture(n_components=k, random_state=self.random_state).fit(Xs)
                bic = gmm.bic(Xs)
                if self.verbose:
                    print(f"[Severity]  GMM(k={k}) BIC={bic:.2f}")
                if (best is None) or (bic < best[0]):
                    best = (bic, gmm)
            except Exception as e:
                if self.verbose:
                    print(f"[Severity]  GMM(k={k}) failed: {e}")

        if best is not None:
            self.gmm_ = best[1]
            if self.verbose:
                print(f"[Severity] Selected GMM with k={self.gmm_.n_components}.")
        else:
            self.pca_ = PCA(n_components=1, random_state=self.random_state).fit(Xs)
            if self.verbose:
                print("[Severity] GMM failed → fallback to PCA(1).")
        return self

    def score(self, row: pd.Series) -> float:
        tavg, tmin, tmax, prcp = float(row["TAVG"]), float(row["TMIN"]), float(row["TMAX"]), float(row["PRCP"])
        base_temp = abs(tavg - 21.5) / 21.5
        base_prcp = np.log1p(max(prcp, 0.0))
        base = 0.75 * base_temp + 0.25 * base_prcp

        x = np.array([[tavg, tmin, tmax, prcp]], dtype=float)
        xs = self.scaler_.transform(x) if self.scaler_ is not None else x

        if self.gmm_ is not None:
            resp = self.gmm_.predict_proba(xs)[0]
            mus = self.scaler_.inverse_transform(self.gmm_.means_)
            comp_pen = []
            for mu in mus:
                mu_tavg, _, _, mu_prcp = mu
                pen = 0.75 * abs(mu_tavg - 21.5) / 21.5 + 0.25 * np.log1p(max(mu_prcp, 0.0))
                comp_pen.append(pen)
            comp_pen = np.array(comp_pen)
            score = float(base * (1.0 + np.dot(resp, comp_pen)))
        elif self.pca_ is not None:
            val = float(abs(self.pca_.transform(xs)[0, 0]))
            score = base * (1.0 + 0.2 * val)
        else:
            score = base

        if self.verbose and self._debug_row_prints_left > 0:
            self._debug_row_prints_left -= 1
            print(f"[Severity] Row: TAVG={tavg:.2f} TMIN={tmin:.2f} TMAX={tmax:.2f} PRCP={prcp:.2f} | "
                  f"base={base:.4f} → severity={score:.4f}")
        return score

    def score_many(self, df_weather_like: pd.DataFrame) -> np.ndarray:
        return df_weather_like.apply(self.score, axis=1).to_numpy()

    def save(self, path: str) -> None:
        joblib.dump({"scaler": self.scaler_, "gmm": self.gmm_, "pca": self.pca_}, path)

    def load(self, path: str) -> "ProbabilisticSeverity":
        d = joblib.load(path)
        self.scaler_, self.gmm_, self.pca_ = d["scaler"], d["gmm"], d["pca"]
        return self


# ------------------------------------
# Route length model (stacking ensemble)
# ------------------------------------
@dataclass
class RouteEnsembleConfig:
    random_state: int = 42
    n_iter: int = 30            # tuning budget
    cv_splits: int = 5
    cv_repeats: int = 10


class RouteLengthEnsembler:
    """
    Small-data-friendly stacking ensemble with randomized tuning and
    rigorous repeated CV. Uses ColumnTransformer to avoid leakage.
    """
    def __init__(self, cfg: RouteEnsembleConfig | None = None, verbose: bool = True) -> None:
        self.cfg = cfg or RouteEnsembleConfig()
        self.verbose = verbose
        self.preprocess_: Optional[ColumnTransformer] = None
        self.stack_: Optional[Pipeline] = None
        self.feature_cols_: Optional[list[str]] = None

    def _build_preprocess(self, df: pd.DataFrame) -> ColumnTransformer:
        num_cols = [c for c in df.columns if df[c].dtype != "object"]
        cat_cols = [c for c in df.columns if df[c].dtype == "object"]
        self.feature_cols_ = num_cols + cat_cols
        if self.verbose:
            print(f"[Model] Preprocess: num={len(num_cols)} cat={len(cat_cols)}")
        return ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), num_cols),
                ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ]
        )

    def _tune(self, name: str, est, space: dict, X: pd.DataFrame, y: pd.Series):
        rkf = RepeatedKFold(n_splits=self.cfg.cv_splits, n_repeats=self.cfg.cv_repeats,
                            random_state=self.cfg.random_state)
        mae = make_scorer(mean_absolute_error, greater_is_better=False)
        pipe = Pipeline([("prep", self.preprocess_), ("model", est)])
        rs = RandomizedSearchCV(
            pipe, {f"model__{k}": v for k, v in space.items()},
            n_iter=self.cfg.n_iter, scoring=mae, cv=rkf,
            random_state=self.cfg.random_state, n_jobs=-1
        )
        if self.verbose:
            print(f"[Model] Tuning {name}… n_iter={self.cfg.n_iter} CV={self.cfg.cv_splits}x{self.cfg.cv_repeats}")
        rs.fit(X, y)
        if self.verbose:
            print(f"[Model]  {name} best params: {rs.best_params_}")
            print(f"[Model]  {name} best MAE (neg): {rs.best_score_:.4f}")
        return rs.best_estimator_.named_steps["model"]

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "RouteLengthEnsembler":
        if self.verbose:
            print("[Model] Fit start… samples:", len(X), "features:", X.shape[1])
        self.preprocess_ = self._build_preprocess(X)

        rf = RandomForestRegressor(random_state=self.cfg.random_state)
        et = ExtraTreesRegressor(random_state=self.cfg.random_state)
        hgb = HistGradientBoostingRegressor(random_state=self.cfg.random_state)
        ridge = RidgeCV(alphas=(0.1, 1.0, 10.0))

        rf_space = {
            "n_estimators": randint(100, 600),
            "max_depth": randint(3, 20),
            "min_samples_split": randint(2, 10),
            "min_samples_leaf": randint(1, 6),
        }
        et_space = {
            "n_estimators": randint(200, 800),
            "max_depth": randint(3, 20),
            "min_samples_split": randint(2, 10),
            "min_samples_leaf": randint(1, 6),
        }
        hgb_space = {
            "max_depth": randint(3, 20),
            "learning_rate": uniform(0.01, 0.19),
            "l2_regularization": uniform(0.0, 0.5),
            "max_bins": randint(64, 255),
        }

        tuned_rf = self._tune("RF", rf, rf_space, X, y)
        tuned_et = self._tune("ET", et, et_space, X, y)
        tuned_hgb = self._tune("HGB", hgb, hgb_space, X, y)

        estimators = [("rf", tuned_rf), ("et", tuned_et), ("hgb", tuned_hgb), ("ridge", ridge)]
        alpha_grid = np.logspace(-4, 2, 60)
        final = StackingRegressor(
            estimators=estimators,
            final_estimator=LassoCV(alphas=alpha_grid, cv=5, random_state=self.cfg.random_state),
            passthrough=False, n_jobs=-1
        )
        if self.verbose:
            print("[Model] Fitting final StackingRegressor…")
        self.stack_ = Pipeline([("prep", self.preprocess_), ("stack", final)]).fit(X, y)
        if self.verbose:
            print("[Model] Fit complete.")
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if self.verbose:
            print("[Model] Predict… samples:", len(X))
        return self.stack_.predict(X)

    def evaluate(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, Any]:
        if self.verbose:
            print("[Eval] RepeatedKFold + LOO…")
        rkf = RepeatedKFold(n_splits=self.cfg.cv_splits, n_repeats=self.cfg.cv_repeats,
                            random_state=self.cfg.random_state)
        scores = cross_validate(
            self.stack_, X, y, cv=rkf, n_jobs=-1,
            scoring={
                "MAE": make_scorer(mean_absolute_error, greater_is_better=False),
                "RMSE": make_scorer(lambda yt, yp: np.sqrt(mean_squared_error(yt, yp)), greater_is_better=False),
                "R2": make_scorer(r2_score),
            },
            return_train_score=False
        )
        # LOO
        loo = LeaveOneOut()
        preds, trues = [], []
        for tr, te in loo.split(X):
            self.stack_.fit(X.iloc[tr], y.iloc[tr])
            preds.append(self.stack_.predict(X.iloc[te])[0])
            trues.append(y.iloc[te].iloc[0])
        loo_mae = mean_absolute_error(trues, preds)
        loo_rmse = np.sqrt(mean_squared_error(trues, preds))
        loo_r2 = r2_score(trues, preds)

        out = {
            "RepeatedCV": {k: float(np.mean(v)) for k, v in scores.items()},
            "LOO": {"MAE": float(loo_mae), "RMSE": float(loo_rmse), "R2": float(loo_r2)},
        }
        if self.verbose:
            print("[Eval] RepeatedCV (mean):", {k: float(np.mean(v)) for k, v in scores.items()})
            print("[Eval] LOO:", out["LOO"])
        return out

    def cv_predictions(self, X: pd.DataFrame, y: pd.Series) -> np.ndarray:
        """Out-of-fold predictions for plotting actual vs predicted and residuals."""
        rkf = RepeatedKFold(n_splits=self.cfg.cv_splits, n_repeats=1, random_state=self.cfg.random_state)
        preds = cross_val_predict(self.stack_, X, y, cv=rkf, n_jobs=-1)
        return preds

    def save(self, path: str) -> None:
        joblib.dump(self.stack_, path)

    def load(self, path: str) -> "RouteLengthEnsembler":
        self.stack_ = joblib.load(path)
        return self
