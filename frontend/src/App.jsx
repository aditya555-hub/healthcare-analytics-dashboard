import { useEffect, useState } from "react";
import axios from "axios";

export default function App() {
  const [status, setStatus] = useState("Connecting...");

  useEffect(() => {
    axios
      .get("http://127.0.0.1:8000/api/health")
      .then((res) => setStatus(`Backend says: ${res.data.status}`))
      .catch(() => setStatus("Backend not reachable"));
  }, []);

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center text-white">
      <h1 className="text-4xl font-bold text-teal-400">
        Healthcare Analytics Dashboard
      </h1>
      <p className="mt-2 text-slate-300">B.Tech Final Year Project</p>
      <p className="mt-6 px-4 py-2 rounded bg-slate-800">{status}</p>
    </div>
  );
}