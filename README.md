# PetroTwin — Intervention Timing Lab (v0.1)
An educational petroleum engineering decision-support prototype comparing immediate, delayed and no-intervention scenarios over a common horizon.

## Run locally
Install Python 3.10 or newer, then in this folder run:
```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Run core tests: `python -m unittest discover -s tests -v`.

## Engineering model
Baseline rate: q(t) = qi exp(-D t/365), where D is annual nominal exponential decline. Successful intervention resets rate to qr at completion and applies the same decline thereafter. Failure returns the well to its baseline trajectory. During intervention the well produces zero. Expected rate after completion is p times successful rate plus (1-p) times baseline. Incremental daily cash equals incremental oil times netback, less intervention cost on the start day. Discount daily cash using (1+r)^(-t/365). NPV penalty is immediate minus delayed incremental NPV, both relative to no intervention. Production difference is restricted to the common evaluation horizon; it is not necessarily permanent reserve loss.

## Limitations
Synthetic defaults; no field calibration, reservoir pressure model, permanent formation damage, variable operating costs, uncertainty distributions, or resource scheduling. Failed interventions assumed to return to baseline; success probability and restored rate independent of delay. This is not an operational decision tool. Novelty has not been established. Future work: field data calibration, delay-dependent outcomes, multiwell rig scheduling, validation.

## Repository
`engine.py` contains dependency-free calculations; `app.py` is the Streamlit interface; `tests/` contains unit tests. Choose a license before public distribution if you intend to allow reuse.
