// frontend/src/components/StatusBanner.tsx -- visible whenever numbers are not real
import { useEffect, useState } from "react";
import { api, Status } from "../api";

const TEXT: Record<string, string> = {
  demo: "DEMO DATA - numbers are placeholders, not project results.",
  training_required: "Model not trained yet - run the pipeline (steps A1-A10).",
  error: "Artefacts failed to load - see API log.",
};

export default function StatusBanner() {
  const [s, setS] = useState<Status | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.status().then(setS).catch(e => setErr(String(e))); }, []);
  if (err) return <div role="alert" className="banner error">API unreachable: {err}</div>;
  if (!s || s.status === "trained") return null;
  return <div role="alert" className={`banner ${s.status}`}>{TEXT[s.status]} {s.detail}</div>;
}
