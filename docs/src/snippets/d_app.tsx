// frontend/src/App.tsx -- layout, navigation and routing for all pages
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { useEffect, useState } from "react";
import { api, Status } from "./api";
import StatusBanner from "./components/StatusBanner";
import Overview from "./pages/Overview";
import SimulatorPage from "./pages/SimulatorPage";
import Explorer from "./pages/Explorer";
import CropComparison from "./pages/CropComparison";
import ResearchLab from "./pages/ResearchLab";
import Methodology from "./pages/Methodology";
import ClimateRisk from "./pages/ClimateRisk";

const PAGES = [
  ["/", "Overview"], ["/simulator", "Weather Impact Simulator"], ["/explorer", "Climate Explorer"],
  ["/crops", "Crop Comparison"], ["/research", "ML Research Lab"], ["/method", "Methodology"],
] as const;

export default function App() {
  const [st, setSt] = useState<Status | null>(null);
  useEffect(() => { api.status().then(setSt).catch(() => setSt(null)); }, []);
  const insightsReady = st?.insights === "ready";
  return (
    <BrowserRouter>
      <header><h1>Weather Impact on Indian Crop Yields</h1>
        <nav>{PAGES.map(([to, label]) => <NavLink key={to} to={to} end>{label}</NavLink>)}
          {insightsReady && <NavLink to="/risk">Climate Risk</NavLink>}</nav>
      </header>
      <StatusBanner />
      <main><Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/explorer" element={<Explorer />} />
        <Route path="/crops" element={<CropComparison />} />
        <Route path="/research" element={<ResearchLab />} />
        <Route path="/method" element={<Methodology />} />
        <Route path="/risk" element={insightsReady ? <ClimateRisk /> : <p>Climate insights pending.</p>} />
      </Routes></main>
    </BrowserRouter>);
}
