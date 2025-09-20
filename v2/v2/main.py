# from __future__ import annotations
# import os, json
# from pathlib import Path
# import numpy as np
# import pandas as pd

# from model_utils import ProbabilisticSeverity, RouteEnsembleConfig, RouteLengthEnsembler
# from plotting_utils import (
#     plot_severity_hist, plot_actual_vs_pred, plot_residuals, plot_route_rankings
# )


# # ---------- PATHS ----------
# HERE = Path(__file__).resolve().parent
# DATA_CANDIDATES = [
#     HERE / "Combined_Weather_Charger_Traffic.csv",
#     HERE.parent / "Combined_Weather_Charger_Traffic.csv",
#     Path("/mnt/data/Combined_Weather_Charger_Traffic.csv"),
# ]
# WEATHER_CANDIDATES = [
#     HERE / "weather_data.csv",
#     HERE.parent / "weather_data.csv",
#     Path("/mnt/data/weather_data.csv"),
# ]
# TRAFFIC_CANDIDATES = [
#     HERE / "Traffic_Volume_Converted.csv",
#     HERE.parent / "Traffic_Volume_Converted.csv",
#     Path("/mnt/data/Traffic_Volume_Converted.csv"),
# ]

# ARTIFACTS = HERE / "artifacts"
# ARTIFACTS.mkdir(exist_ok=True, parents=True)


# def find_first(paths: list[Path]) -> Path:
#     for p in paths:
#         if p.exists():
#             return p
#     raise FileNotFoundError(f"None of these paths exist:\n" + "\n".join(str(p) for p in paths))


# def load_combined(path: Path) -> pd.DataFrame:
#     print(f"[Load] Combined dataset → {path}")
#     df = pd.read_csv(path)

#     def as_rate(x):
#         if pd.isna(x): return np.nan
#         s = str(x).strip().lower()
#         if s in ("free", ""): return 0.0
#         digits = "".join(ch for ch in s if (ch.isdigit() or ch == "." or ch == "-"))
#         try: return float(digits) if digits else 0.0
#         except: return 0.0

#     def as_minutes(x):
#         if pd.isna(x): return np.nan
#         s = str(x).lower()
#         if "hour" in s:
#             try: return float("".join(ch for ch in s if ch.isdigit())) * 60.0
#             except: return np.nan
#         digits = "".join(ch for ch in s if (ch.isdigit() or ch == "."))
#         return float(digits) if digits else np.nan

#     # add numerics if present
#     if "RatePerHour" in df.columns:
#         df["RatePerHour_num"] = df["RatePerHour"].map(as_rate)
#     if "MaxTime" in df.columns:
#         df["MaxTime_num"] = df["MaxTime"].map(as_minutes)

#     # keep minimal required set if present
#     keep = [c for c in [
#         "InfrastructureID","Latitude","Longitude",
#         "TAVG","PRCP","TMAX","TMIN",
#         "Traffic_Label","Traffic_Direction","Traffic_Length","Traffic_Year",
#         "RatePerHour_num","MaxTime_num"
#     ] if c in df.columns]
#     df = df[keep].copy()

#     # simple imputations
#     for c in ["RatePerHour_num","MaxTime_num"]:
#         if c in df.columns:
#             df[c] = df[c].fillna(df[c].median())

#     print("[Load] Combined shape:", df.shape)
#     return df


# def load_weather(path: Path) -> pd.DataFrame:
#     print(f"[Load] Weather dataset → {path}")
#     df = pd.read_csv(path)
#     cols = [c for c in ["TAVG","TMIN","TMAX","PRCP"] if c in df.columns]
#     df = df[cols].copy()
#     print("[Load] Weather shape:", df.shape)
#     return df


# def try_merge_traffic(df_combined: pd.DataFrame, traffic_path: Path) -> pd.DataFrame:
#     # Optional: bring a traffic field if present
#     if not traffic_path.exists():
#         print("[Traffic] Optional traffic file not found → skip.")
#         return df_combined
#     try:
#         tv = pd.read_csv(traffic_path)
#         print(f"[Traffic] Loaded extra traffic ({traffic_path}), shape:", tv.shape)
#         # If there is a matching key (e.g., Traffic_Label), do a light merge demo:
#         key = "Traffic_Label"
#         if key in df_combined.columns and key in tv.columns:
#             tv_small = tv[[key]].drop_duplicates()
#             merged = df_combined.merge(tv_small, on=key, how="left")
#             print("[Traffic] Merged on Traffic_Label; shape:", merged.shape)
#             return merged
#         else:
#             print("[Traffic] No common key to merge; skipping merge.")
#             return df_combined
#     except Exception as e:
#         print("[Traffic] Merge failed:", e)
#         return df_combined


# def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
#     if "Traffic_Length" not in df.columns:
#         raise ValueError("Target column 'Traffic_Length' missing in combined dataset.")
#     y = df["Traffic_Length"].astype(float)
#     X = df.drop(columns=["Traffic_Length"])
#     return X, y


# def main():
#     combined_path = find_first(DATA_CANDIDATES)
#     weather_path  = find_first(WEATHER_CANDIDATES)
#     try:
#         traffic_path  = find_first(TRAFFIC_CANDIDATES)
#     except FileNotFoundError:
#         traffic_path = TRAFFIC_CANDIDATES[-1]  # non-existent placeholder

#     dfc = load_combined(combined_path)
#     dfc = try_merge_traffic(dfc, traffic_path)
#     dfw = load_weather(weather_path)

#     # -------- Severity model --------
#     sev = ProbabilisticSeverity(verbose=True).fit(dfw)
#     sev.enable_row_debug(3)  # print a few rows of per-row scoring
#     # for plotting, score all weather rows
#     w_scores = sev.score_many(dfw)
#     plot_severity_hist(w_scores, ARTIFACTS / "weather_severity_distribution.png")

#     # -------- ML features/target --------
#     X, y = build_features(dfc)

#     # -------- Train ensemble --------
#     cfg = RouteEnsembleConfig(n_iter=30, cv_splits=5, cv_repeats=10)
#     model = RouteLengthEnsembler(cfg, verbose=True).fit(
#         X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
#         y
#     )

#     # -------- Evaluate --------
#     evals = model.evaluate(
#         X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
#         y
#     )
#     (ARTIFACTS / "metrics.json").write_text(json.dumps(evals, indent=2))
#     print("\n=== Metrics (saved to artifacts/metrics.json) ===")
#     print(json.dumps(evals, indent=2))

#     # Out-of-fold predictions for plots
#     y_pred_oof = model.cv_predictions(
#         X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
#         y
#     )
#     plot_actual_vs_pred(y.to_numpy(), y_pred_oof, ARTIFACTS / "actual_vs_pred.png")
#     plot_residuals(y.to_numpy(), y_pred_oof, ARTIFACTS / "residuals_vs_pred.png")

#     # -------- Scenario demo (weather-aware ranking) --------
#     base_cols = [c for c in [
#         "InfrastructureID","Latitude","Longitude","TAVG","PRCP","TMAX","TMIN",
#         "Traffic_Label","Traffic_Direction","Traffic_Year","RatePerHour_num","MaxTime_num"
#     ] if c in dfc.columns]
#     demo_df = dfc[base_cols].copy()

#     scenarios = {
#         "mild_21C": dict(TAVG=21.5, TMIN=18.0, TMAX=27.0, PRCP=0.0),
#         "hot_35C":  dict(TAVG=35.0, TMIN=28.0, TMAX=40.0, PRCP=0.0),
#         "cold_wet": dict(TAVG=5.0,   TMIN=0.0,  TMAX=10.0, PRCP=1.2),
#     }
#     alpha = 0.25  # weather penalty weight

#     rank_df = pd.DataFrame()
#     if "InfrastructureID" in demo_df.columns:
#         rank_df["InfrastructureID"] = demo_df["InfrastructureID"].astype(str)
#     else:
#         rank_df["InfrastructureID"] = [f"R{i}" for i in range(len(demo_df))]

#     for name, sc in scenarios.items():
#         df_in = demo_df.copy()
#         for k, v in sc.items():
#             if k in df_in.columns:
#                 df_in[k] = v
#             else:
#                 df_in.insert(0, k, v)  # add if not present

#         base_pred = model.predict(df_in.drop(columns=[c for c in ["InfrastructureID"] if c in df_in.columns]))
#         sev_vec = np.array([sev.score(pd.Series(sc))] * len(df_in))
#         adjusted = base_pred * (1.0 + alpha * sev_vec)

#         rank_df[name] = adjusted

#         # print top 5 for each scenario
#         top5 = pd.DataFrame({
#             "InfrastructureID": rank_df["InfrastructureID"],
#             "adjusted_length": adjusted
#         }).sort_values("adjusted_length").head(5)
#         print(f"\n[Scenario: {name}] Top 5 routes:")
#         print(top5.to_string(index=False))

#     # plot grouped bar for top N by first scenario
#     plot_route_rankings(rank_df.copy(), list(scenarios.keys()), "InfrastructureID",
#                         ARTIFACTS / "route_rankings_scenarios.png",
#                         title="Route Rankings by Weather Scenario",
#                         top_n=5)

#     # -------- Save models --------
#     from joblib import dump
#     model_path = ARTIFACTS / "stacking_model.joblib"
#     sev_path = ARTIFACTS / "severity_model.joblib"
#     model.save(str(model_path))
#     sev.save(str(sev_path))
#     print(f"\n[Save] Models saved → {model_path.name}, {sev_path.name}")
#     print(f"[Done] Artifacts written to: {ARTIFACTS.resolve()}")


# if __name__ == "__main__":
#     main()


#-------------------------------------

from __future__ import annotations
import os, json, argparse
from pathlib import Path
import numpy as np
import pandas as pd

from model_utils import ProbabilisticSeverity, RouteEnsembleConfig, RouteLengthEnsembler
from plotting_utils import (
    plot_severity_hist, plot_actual_vs_pred, plot_residuals, plot_route_rankings, plot_from_to_scores
)
from geo_utils import total_via_point_km

# ---------- PATHS ----------
HERE = Path(__file__).resolve().parent
DATA_CANDIDATES = [
    HERE / "Combined_Weather_Charger_Traffic.csv",
    HERE.parent / "Combined_Weather_Charger_Traffic.csv",
    Path("/mnt/data/Combined_Weather_Charger_Traffic.csv"),
]
WEATHER_CANDIDATES = [
    HERE / "weather_data.csv",
    HERE.parent / "weather_data.csv",
    Path("/mnt/data/weather_data.csv"),
]
TRAFFIC_CANDIDATES = [
    HERE / "Traffic_Volume_Converted.csv",
    HERE.parent / "Traffic_Volume_Converted.csv",
    Path("/mnt/data/Traffic_Volume_Converted.csv"),
]
ARTIFACTS = HERE / "artifacts"
ARTIFACTS.mkdir(exist_ok=True, parents=True)

def find_first(paths: list[Path]) -> Path:
    for p in paths:
        if p.exists():
            return p
    raise FileNotFoundError("Missing data: " + " | ".join(str(p) for p in paths))

def load_combined(path: Path) -> pd.DataFrame:
    print(f"[Load] Combined dataset → {path}")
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

    if "RatePerHour" in df.columns: df["RatePerHour_num"] = df["RatePerHour"].map(as_rate)
    if "MaxTime" in df.columns: df["MaxTime_num"] = df["MaxTime"].map(as_minutes)

    keep = [c for c in [
        "InfrastructureID","Latitude","Longitude",
        "TAVG","PRCP","TMAX","TMIN",
        "Traffic_Label","Traffic_Direction","Traffic_Length","Traffic_Year",
        "RatePerHour_num","MaxTime_num"
    ] if c in df.columns]
    df = df[keep].copy()

    for c in ["RatePerHour_num","MaxTime_num"]:
        if c in df.columns:
            df[c] = df[c].fillna(df[c].median())

    print("[Load] Combined shape:", df.shape)
    return df

def load_weather(path: Path) -> pd.DataFrame:
    print(f"[Load] Weather dataset → {path}")
    df = pd.read_csv(path)
    cols = [c for c in ["TAVG","TMIN","TMAX","PRCP"] if c in df.columns]
    df = df[cols].copy()
    print("[Load] Weather shape:", df.shape)
    return df

def try_merge_traffic(dfc: pd.DataFrame, traffic_path: Path) -> pd.DataFrame:
    if not traffic_path.exists():
        print("[Traffic] Optional traffic file not found → skip.")
        return dfc
    try:
        tv = pd.read_csv(traffic_path)
        print(f"[Traffic] Loaded ({traffic_path}), shape:", tv.shape)
        # demo merge on Traffic_Label if exists
        if "Traffic_Label" in dfc.columns and "Traffic_Label" in tv.columns:
            tv_small = tv[["Traffic_Label"]].drop_duplicates()
            merged = dfc.merge(tv_small, on="Traffic_Label", how="left")
            print("[Traffic] Merged on Traffic_Label; shape:", merged.shape)
            return merged
        print("[Traffic] No common key → skip merge.")
        return dfc
    except Exception as e:
        print("[Traffic] Merge failed:", e)
        return dfc

def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    if "Traffic_Length" not in df.columns:
        raise ValueError("Target column 'Traffic_Length' missing in combined dataset.")
    y = df["Traffic_Length"].astype(float)
    X = df.drop(columns=["Traffic_Length"])
    return X, y

# ---------------- From/To routing ----------------
def suggest_routes_from_to(
    model: RouteLengthEnsembler,
    sev: ProbabilisticSeverity,
    df_catalog: pd.DataFrame,
    origin_lat: float, origin_lon: float,
    dest_lat: float, dest_lon: float,
    weather: dict,                       # {"TAVG":..,"TMIN":..,"TMAX":..,"PRCP":..}
    alpha: float = 0.25,
    geo_weight: float = 0.4,             # weight of geometric distance term in scoring
    top_k: int = 5,
    candidate_k: int = 20
) -> pd.DataFrame:
    """
    Returns ranked candidate stops (typically chargers in df_catalog)
    for a trip from (origin) → (dest), with a 0–100 score.
    """
    base_cols = [c for c in [
        "InfrastructureID","Latitude","Longitude","TAVG","PRCP","TMAX","TMIN",
        "Traffic_Label","Traffic_Direction","Traffic_Year","RatePerHour_num","MaxTime_num"
    ] if c in df_catalog.columns]
    cat = df_catalog[base_cols].copy()

    # overwrite weather for all candidates with requested scenario
    for k, v in weather.items():
        if k in cat.columns: cat[k] = v
        else: cat[k] = v

    # compute geo detour via each candidate
    o = (origin_lat, origin_lon)
    d = (dest_lat, dest_lon)
    geo_detour_km = []
    for _, r in cat.iterrows():
        p = (float(r["Latitude"]), float(r["Longitude"]))
        geo_detour_km.append(total_via_point_km(o, p, d))
    cat["geo_detour_km"] = geo_detour_km

    # model prediction (baseline length)
    X_in = cat.drop(columns=[c for c in ["InfrastructureID"] if c in cat.columns])
    base_pred = model.predict(X_in)
    # single severity (same weather for all)
    severity = sev.score(pd.Series(weather))
    adjusted = base_pred * (1.0 + alpha * severity)

    # score: combine normalized (low is good) adjusted and geographic detour
    # invert via min-max → higher is better
    def minmax(a):
        a = np.asarray(a, dtype=float)
        if np.allclose(a.max(), a.min()):
            return np.ones_like(a)
        return (a.max() - a) / (a.max() - a.min())

    norm_adj = minmax(adjusted)
    norm_geo = minmax(cat["geo_detour_km"].to_numpy())
    score = (1.0 - geo_weight) * norm_adj + geo_weight * norm_geo
    score = 100.0 * score

    out = pd.DataFrame({
        "InfrastructureID": cat.get("InfrastructureID", pd.Series([f"R{i}" for i in range(len(cat))])).astype(str),
        "lat": cat["Latitude"], "lon": cat["Longitude"],
        "geo_detour_km": cat["geo_detour_km"],
        "base_length": base_pred,
        "severity": severity,
        "adjusted_length": adjusted,
        "score": score
    })

    # take best candidate_k by score first, then top_k
    out = out.sort_values("score", ascending=False).head(candidate_k)
    top = out.sort_values("score", ascending=False).head(top_k).reset_index(drop=True)
    # nice label for plotting
    top["label"] = top["InfrastructureID"].astype(str) + " (" + top["lat"].round(3).astype(str) + "," + top["lon"].round(3).astype(str) + ")"
    return top

def main():
    # -------- args --------
    ap = argparse.ArgumentParser(description="Weather-aware routing (train + from/to suggestions)")
    ap.add_argument("--from", dest="from_ll", type=str, default="", help="origin 'lat,lon'")
    ap.add_argument("--to", dest="to_ll", type=str, default="", help="destination 'lat,lon'")
    ap.add_argument("--tavg", type=float, default=21.5)
    ap.add_argument("--tmin", type=float, default=18.0)
    ap.add_argument("--tmax", type=float, default=27.0)
    ap.add_argument("--prcp", type=float, default=0.0)
    ap.add_argument("--alpha", type=float, default=0.25, help="weather penalty weight")
    ap.add_argument("--geo_weight", type=float, default=0.4, help="geometric detour weight in score")
    ap.add_argument("--top_k", type=int, default=5)
    args = ap.parse_args()

    combined_path = find_first(DATA_CANDIDATES)
    weather_path  = find_first(WEATHER_CANDIDATES)
    try:
        traffic_path  = find_first(TRAFFIC_CANDIDATES)
    except FileNotFoundError:
        traffic_path = TRAFFIC_CANDIDATES[-1]

    dfc = load_combined(combined_path)
    dfc = try_merge_traffic(dfc, traffic_path)
    dfw = load_weather(weather_path)

    # -------- train severity + model --------
    sev = ProbabilisticSeverity(verbose=True).fit(dfw)
    w_scores = sev.score_many(dfw)
    plot_severity_hist(w_scores, ARTIFACTS / "weather_severity_distribution.png")

    X, y = build_features(dfc)
    cfg = RouteEnsembleConfig(n_iter=30, cv_splits=5, cv_repeats=10)
    model = RouteLengthEnsembler(cfg, verbose=True).fit(
        X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
        y
    )

    # evaluation + plots
    evals = model.evaluate(
        X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
        y
    )
    (ARTIFACTS / "metrics.json").write_text(json.dumps(evals, indent=2))
    y_pred_oof = model.cv_predictions(
        X.drop(columns=[c for c in ["InfrastructureID"] if c in X.columns]),
        y
    )
    plot_actual_vs_pred(y.to_numpy(), y_pred_oof, ARTIFACTS / "actual_vs_pred.png")
    plot_residuals(y.to_numpy(), y_pred_oof, ARTIFACTS / "residuals_vs_pred.png")

    # always keep previous scenario demo too (optional)
    if len(dfc) >= 5:
        base_cols = [c for c in [
            "InfrastructureID","Latitude","Longitude","TAVG","PRCP","TMAX","TMIN",
            "Traffic_Label","Traffic_Direction","Traffic_Year","RatePerHour_num","MaxTime_num"
        ] if c in dfc.columns]
        demo_df = dfc[base_cols].copy()
        scenarios = {
            "mild_21C": dict(TAVG=21.5, TMIN=18.0, TMAX=27.0, PRCP=0.0),
            "hot_35C":  dict(TAVG=35.0, TMIN=28.0, TMAX=40.0, PRCP=0.0),
            "cold_wet": dict(TAVG=5.0,   TMIN=0.0,  TMAX=10.0, PRCP=1.2),
        }
        alpha_demo = 0.25
        rank_df = pd.DataFrame({"InfrastructureID": demo_df.get("InfrastructureID", pd.Series([f"R{i}" for i in range(len(demo_df))])).astype(str)})
        for name, sc in scenarios.items():
            df_in = demo_df.copy()
            for k, v in sc.items():
                if k in df_in.columns: df_in[k] = v
                else: df_in[k] = v
            base_pred = model.predict(df_in.drop(columns=[c for c in ["InfrastructureID"] if c in df_in.columns]))
            sev_val = sev.score(pd.Series(sc))
            adjusted = base_pred * (1.0 + alpha_demo * sev_val)
            rank_df[name] = adjusted
        plot_route_rankings(rank_df.copy(), list(scenarios.keys()), "InfrastructureID",
                            ARTIFACTS / "route_rankings_scenarios.png",
                            title="Route Rankings by Weather Scenario", top_n=5)

    # -------- from/to suggestion if args provided --------
    if args.from_ll and args.to_ll:
        try:
            o_lat, o_lon = map(float, args.from_ll.split(","))
            d_lat, d_lon = map(float, args.to_ll.split(","))
        except Exception:
            raise SystemExit("Invalid --from/--to. Use: --from 'lat,lon' --to 'lat,lon'")

        weather = {"TAVG": args.tavg, "TMIN": args.tmin, "TMAX": args.tmax, "PRCP": args.prcp}
        top = suggest_routes_from_to(
            model, sev, dfc,
            origin_lat=o_lat, origin_lon=o_lon,
            dest_lat=d_lat, dest_lon=d_lon,
            weather=weather, alpha=args.alpha,
            geo_weight=args.geo_weight, top_k=args.top_k, candidate_k=20
        )
        print("\n=== From/To Suggestions (Top) ===")
        print(top[["InfrastructureID","lat","lon","geo_detour_km","adjusted_length","score"]].to_string(index=False))

        # save artifacts
        (ARTIFACTS / "from_to_results.json").write_text(top.to_json(orient="records", indent=2))
        plot_from_to_scores(top[["label","score"]].copy(), ARTIFACTS / "from_to_scores.png",
                            title="From→To Candidate Scores")
        print(f"\n[Done] From/To artifacts saved under: {ARTIFACTS.resolve()}")

if __name__ == "__main__":
    main()
