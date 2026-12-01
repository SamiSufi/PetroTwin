# PetroTwin | Engineering Studio v1.0
Educational petroleum engineering decision-support prototype. Run `pip install -r requirements.txt` then `streamlit run app.py`. On Streamlit Community Cloud use app.py on main. Upload the original Volve production workbook in the sidebar (not included or redistributed).

## Modules
Historical oil/water/gas, volume-weighted water cut and GOR, zero-oil episodes, historical log-linear exponential decline fit and positive-day P75 benchmark; Arps exponential/hyperbolic/harmonic scenario forecasts; incremental NPV, ROI and payback; common-date multiwell ranking; identical-rig scheduling with up to six jobs; one-at-a-time sensitivity; CSV and text exports.

## Assumptions
Rates use reported calendar-day volumes, not operating-hour-normalised rates. Missing observations are excluded, explicit zeros included. Oil/water converted from Sm³ to bbl at 6.28981; gas Sm³ to scf at 35.3147. Historical benchmarks do not predict intervention success. Scenario decline parameters, costs, recovery, success probabilities and netbacks are assumptions. Failed intervention returns to baseline; downtime has zero production. NPV relative to no intervention uses daily discounting; ROI is undiscounted net cash divided by cost; payback is the first nonnegative cumulative cash after intervention start. Finite-horizon volume difference is not permanent reserve loss. Portfolio ranking uses common-date records with at least 80% coverage and at least 14 positive days. Scheduler enumerates feasible no-idle job orders on identical rigs, can omit uneconomic jobs, and does not represent mobilisation, crew, equipment compatibility or safety constraints. Sensitivity is deterministic, not probabilistic. Not field-validated or suitable for operational decisions. No claim of novelty.

## Tests
`python -m unittest discover -s tests` from project root. Streamlit runtime requires dependencies installed.

## Data
Equinor Volve historical production workbook, supplied by user; consult original dataset terms before redistribution. No dataset is bundled.
