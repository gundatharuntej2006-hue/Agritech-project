# AgriTech frontend

Run these commands from `frontend/` with Node.js 20 or newer.

```sh
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173). The app expects the Role B API at `http://localhost:8000/api`. Set `VITE_API` in `.env.local` if the API uses a different URL, then restart Vite.

Overview, Weather Simulator and Methodology are available. The app reads the model status before requesting results. When the API is offline or the model needs training, the UI shows the status and keeps numerical results out of view. Use the backend's demo artefacts to try the simulator before the first trained model is available.

```sh
npm test
npm run build
```

The frontend tests use mocked responses. Run the app with the Role B API to check agreement with live artefacts.
