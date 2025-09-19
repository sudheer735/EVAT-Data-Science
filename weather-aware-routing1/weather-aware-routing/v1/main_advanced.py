from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path

from model_advanced import ProbabilisticSeverity, RouteEnsembleConfig, RouteLengthEnsembler

current_dir = Path(__file__).resolve().parent
data_dir = current_dir.parent
COMBINED = data_dir / "Combined_Weather_Charger_Traffic.csv"
WEATHER = data_dir / "weather_data.csv"

def load_combined(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)

    def as_rate(x):
        if pd.isna(x): return np.nan
        s = str(x).strip().lower()
        if s in ("free", ""): return 0.0
        digits = "".join(ch for ch in s if (ch.isdigit() or ch == "." or ch == "-"))
        try: return float(digits) if digits else 0.0
        except: return 0.0

    def as_minutes(x):
        if pd.isna(x): return np.nan
        s = str(x).lower()
        if "hour" in s:
            try: return float("".join(ch for ch in s if ch.isdigit())) * 60.0
            except: return np.nan
        digits = "".join(ch for ch in s if (ch.isdigit() or ch == "."))
        return float(digits) if digits else np.nan

    df["RatePerHour_num"] = df["RatePerHour"].map(as_rate)
    df["MaxTime_num"] = df["MaxTime"].map(as_minutes)

    keep = [
        "InfrastructureID","Latitude","Longitude",
        "TAVG","PRCP","TMAX","TMIN",
        "Traffic_Label","Traffic_Direction","Traffic_Length","Traffic_Year",
        "RatePerHour_num","MaxTime_num"
    ]
    df = df[keep].copy()

    for c in ["RatePerHour_num","MaxTime_num"]:
        df[c] = df[c].fillna(df[c].median())
    return df

def load_weather(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df[["TAVG","TMIN","TMAX","PRCP"]].copy()

def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    y = df["Traffic_Length"].astype(float)
    X = df.drop(columns=["Traffic_Length"])
    return X, y

def demo_ranking(df: pd.DataFrame, model: RouteLengthEnsembler, sev: ProbabilisticSeverity) -> None:
    
    scenarios = [
        dict(TAVG=21.5, TMIN=18.0, TMAX=27.0, PRCP=0.0),   
        dict(TAVG=35.0, TMIN=28.0, TMAX=40.0, PRCP=0.0),   
        dict(TAVG=5.0,   TMIN=0.0,  TMAX=10.0, PRCP=1.2),  
    ]
    base_df = df[[
        "InfrastructureID","Latitude","Longitude","TAVG","PRCP","TMAX","TMIN",
        "Traffic_Label","Traffic_Direction","Traffic_Year","RatePerHour_num","MaxTime_num"
    ]].copy()

    for sc in scenarios:
        df_in = base_df.copy()
        for k, v in sc.items():
            df_in[k] = v

        base = model.predict(df_in.drop(columns=["InfrastructureID"]))
        severity = np.array([sev.score(pd.Series(sc))] * len(df_in))
        alpha = 0.25  
        adjusted = base * (1.0 + alpha * severity)

        out = (pd.DataFrame({
            "InfrastructureID": df_in["InfrastructureID"],
            "base_length": base,
            "severity": severity,
            "adjusted_length": adjusted
        })
        .sort_values("adjusted_length")
        .head(5))

        print(f"\nTop 5 under scenario {sc}:")
        print(out.to_string(index=False))

def main():
    dfc = load_combined(COMBINED)
    dfw = load_weather(WEATHER)
    X, y = build_features(dfc)

    
    sev = ProbabilisticSeverity().fit(dfw)

    
    cfg = RouteEnsembleConfig(n_iter=30, cv_splits=5, cv_repeats=10)
    ensembler = RouteLengthEnsembler(cfg).fit(X.drop(columns=["InfrastructureID"]), y)
    ensembler.store_training_target(y)

    evals = ensembler.evaluate(X.drop(columns=["InfrastructureID"]), y)
    print("\n=== Evaluation (advanced) ===")
    print(evals)

    
    demo_ranking(dfc, ensembler, sev)

if __name__ == "__main__":
    main()
