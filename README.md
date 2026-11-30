# Combustion Studio

JavaScript engineering dashboard powered by Cantera and FastAPI. No simulated placeholder results.

## Run locally

Python 3.11 or 3.12 recommended.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Windows activation: `.venv\Scripts\activate`. Open http://127.0.0.1:8000. API docs: `/docs`.

## Models

* HP equilibrium: adiabatic flame temperature, thermodynamic properties, wet mole fractions.
* Phi sweep: temperature and species profiles; summary and composition refer to the single selected phi.
* Batch reactor: constant pressure or volume; ignition delay estimated from the sampled maximum dT/dt, only reported with at least 200 K temperature rise. Resolution is duration/500; adjust duration and verify convergence.
* Free flame: laminar burning velocity, temperature, species and volumetric heat release profiles. Convergence is not guaranteed.

Fuel and oxidizer are mole ratio strings, e.g. `CH4:0.8,H2:0.2` and `O2:1,N2:3.76`. Only use species in the selected mechanism. Pressure is absolute bar. JSON includes full case and Cantera version; CSV exports profile or composition. Equilibrium concentrations are not actual emissions. Mechanism applicability and numerical convergence require engineering validation.

## Hosting

GitHub stores the source; GitHub Pages alone cannot execute this Python backend. Use a local server or deploy the included Dockerfile to a container host. Public deployments require authentication, request limits, solver timeouts and resource isolation, not included here.

## Tests

`python -m pytest` and `node --check static/app.js`.

## Roadmap

Heating values, heatmaps, CSTR/PFR, mechanism upload, sensitivity analysis, dry/reference oxygen emissions and browser WASM execution.
