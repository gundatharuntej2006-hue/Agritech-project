# AgriTech frontend

Run these commands from `frontend/` with Node.js 20 or newer.

```sh
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173). The app expects the Role B API at `http://localhost:8000/api`. Set `VITE_API` in `.env.local` if the API uses a different URL, then restart Vite.

For the demo API, run these commands from the root of Tharun's backend checkout in a separate PowerShell window.

```powershell
$env:ARTIFACT_DIR = "artifacts_demo"
py -m uvicorn backend.app.main:app
```

The frontend includes Overview, Weather Simulator, Climate Explorer, Crop Comparison, ML Research Lab, Methodology and Climate Risk. The app reads the model status before requesting results. When the API is offline or the model needs training, the UI shows the status and keeps numerical results out of view. Use the backend's demo artefacts to try the simulator with labelled fixture data.

Methodology prefers `/api/meta/features`. Without live metadata, it shows the names, groups, units and descriptions exported in the `artifacts-v1` feature catalogue, including IMD and monthly departures. Training ranges come from the live API.

### Interactive map

Climate Risk appears once the API reports that its insights match the loaded model. The page gets all estimates from the vulnerability endpoint and joins them to the district boundaries by state and district. Prepare the geometry with `python figures/make_map_data.py` at the repository root and copy it before starting Vite or building the frontend.

```powershell
New-Item -ItemType Directory -Path frontend/public -Force | Out-Null
Copy-Item artifacts/insights/districts.geojson frontend/public/districts.geojson
```

For demo mode, use `artifacts_demo/insights/districts.geojson` instead. Use the boundaries from the same release as the running API. The local asset is Git-ignored. To serve it from a different URL, set `VITE_DISTRICT_MAP` for an npm build, or pass the geometry to nginx at `/districts.geojson` at deployment. The rankings remain available when the boundary file is missing.

```sh
npm test
npm run build
```

The frontend tests use mocked responses. Run the app with the Role B API to check agreement with live artefacts.

## Docker

Build with `./frontend` as the context. nginx serves the production bundle on port 80, so map `5173:80` in Compose to keep the same browser URL as Vite. The default API URL is `http://localhost:8000/api`. To override it, pass `VITE_API` under the Compose service's `build.args` because Vite sets the URL when it builds the bundle.
