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

Overview, Weather Simulator and Methodology are available. The app reads the model status before requesting results. When the API is offline or the model needs training, the UI shows the status and keeps numerical results out of view. Use the backend's demo artefacts to try the simulator before the first trained model is available.

Methodology prefers `/api/meta/features`. Without live metadata, it shows the names, groups, units and descriptions exported in the `artifacts-v1` feature catalogue, including IMD and monthly departures. Training ranges come from the live API.

```sh
npm test
npm run build
```

The frontend tests use mocked responses. Run the app with the Role B API to check agreement with live artefacts.

## Docker

Build with `./frontend` as the context. nginx serves the production bundle on port 80, so map `5173:80` in Compose to keep the same browser URL as Vite. The default API URL is `http://localhost:8000/api`. To override it, pass `VITE_API` under the Compose service's `build.args` because Vite sets the URL when it builds the bundle.
