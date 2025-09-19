# Weather‑Aware Routing Engine for Electric Vehicles

This repository contains a complete, end‑to‑end workflow for building a weather‑aware
routing engine tailored to electric vehicles (EVs).  The project is broken down
into the following modules:

* **`data_loader.py`** – Functions to load and clean the supplied datasets
  (`Combined_Weather_Charger_Traffic.csv`, `Traffic_Volume_Converted.csv` and
  `weather_data.csv`).  It handles missing values, converts categorical
  features into numeric form and returns ready‑to‑use Pandas data frames.

* **`eda.py`** – Exploratory data analysis helpers.  It computes basic
  summaries, prints descriptive statistics and saves correlation plots and
  distribution charts that are helpful when understanding the underlying
  structure of the data.  The EDA routines are designed to run quickly on the
  limited sample sizes provided.

* **`model.py`** – Defines and trains the machine learning models used by
  the routing engine.  A K–means clustering model groups weather
  observations into `n_clusters` based on temperature and precipitation,
  producing a **weather severity score** for each cluster.  A random forest
  regressor predicts baseline travel lengths using the cleaned features from
  the combined dataset.  Both models can be saved to disk and reloaded for
  inference.

* **`engine.py`** – Implements a simple dynamic routing engine.  Given
  current weather conditions (e.g., average temperature and precipitation), it
  predicts the baseline travel length for each route, adjusts the travel
  estimate based on the weather severity score and returns a ranked list of
  suggested charging locations.  The module exposes two high‑level methods:
  `rank_routes()` for ranking all available routes and `get_best_route()`
  for returning the single most efficient route under the current weather.

* **`main.py`** – A driver script tying together the data loader, EDA, model
  training and routing engine.  Executing this script will:

  1. Load and clean the datasets.
  2. Perform exploratory analysis and save charts into the `plots` folder.
  3. Train the K–means clustering model and the random forest regressor.
  4. Save the trained models into the `artifacts` directory.
  5. Demonstrate how to use the routing engine by ranking the available
     charging locations for a sample set of weather conditions.

The project leverages scikit‑learn for both the clustering and the regression
model.  The resulting code is modular and easy to extend; for example, if
additional sensors or energy consumption labels become available you can
substitute the random forest model with another supervised algorithm or add
additional clustering logic.  See the in‑line comments for guidance.

## Getting Started

1. Ensure that all CSV files supplied with the task are located in the same
   directory as this repository (`../Combined_Weather_Charger_Traffic.csv`,
   `../Traffic_Volume_Converted.csv` and `../weather_data.csv`).
2. Install dependencies (scikit‑learn, matplotlib, pandas and seaborn are
   required).  These packages should already be available in most Python
   environments; if not, install them via `pip install -r requirements.txt`.
3. Run the main script:

   ```bash
   python main.py
   ```

This will train the models, produce EDA plots and demonstrate route
recommendations.  After training, the models are saved into the `artifacts`
directory so they can be reused without retraining.

## Notes

* **Weather severity scores.**  Because the supplied datasets do not include
  labelled energy‑consumption or travel‑time penalties, the code applies
  unsupervised clustering to the weather variables (`TAVG`, `TMAX`, `TMIN` and
  `PRCP`).  Each cluster is then assigned a severity score based on its
  relative deviation from an optimal EV operating temperature (21.5 °C) and
  precipitation.  These scores serve as multipliers on the baseline travel
  lengths predicted by the random forest model.

* **Baselines and adjustments.**  The random forest model predicts the
  baseline route length in kilometres; the weather severity score then
  adjusts this estimate.  The adjustment factors are defined in
  `model.py` and can be tweaked to reflect domain knowledge or further
  research.

* **Visualization.**  EDA plots are saved into the `plots` folder when
  running `main.py`.  These include correlation heatmaps and pairwise
  scatter plots coloured by the weather severity cluster, helping you
  interpret how different conditions might influence travel.

## Legal

All data supplied for this project is assumed to be free of personally
identifiable information (PII).  The models and code here are examples
designed for educational purposes and should not be relied upon for
mission‑critical routing decisions without thorough validation in a
production environment.