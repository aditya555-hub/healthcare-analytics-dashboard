import { useEffect, useState } from "react";
import axios from "axios";
import {
  ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";

const API = "http://127.0.0.1:8000/api";
const COLORS = ["#14b8a6", "#6366f1", "#f59e0b", "#ef4444", "#10b981", "#3b82f6"];
const tip = { contentStyle: { background: "#1e293b", border: "none", borderRadius: 8, color: "#fff" } };
const axis = { stroke: "#94a3b8", fontSize: 12 };

export default function LiveMonitor() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () =>
    axios.get(`${API}/live/overview`)
      .then((r) => { setData(r.data); setError(""); })
      .catch(() => setError("Backend not reachable"));

  useEffect(() => {
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, []);

  const refreshNow = async () => {
    setBusy(true);
    try { await axios.post(`${API}/live/refresh`); await load(); }
    catch { setError("Refresh failed"); }
    setBusy(false);
  };

  if (!data) return <p className="text-slate-400">{error || "Loading..."}</p>;

  const time = data.last_refresh ? new Date(data.last_refresh).toLocaleTimeString() : "waiting...";

  return (
    <div>
      <div className="flex flex-wrap items-center gap-4 mb-6">
        <span className="flex items-center gap-2 text-sm">
          <span className="h-3 w-3 rounded-full bg-green-500 animate-pulse" /> LIVE
        </span>
        <span className="text-slate-400 text-sm">Source: HL7 FHIR server (hapi.fhir.org)</span>
        <span className="text-slate-400 text-sm">Last refresh: {time}</span>
        <button onClick={refreshNow} disabled={busy}
          className="px-3 py-2 text-sm rounded-lg bg-teal-600 hover:bg-teal-500 disabled:opacity-50">
          {busy ? "Refreshing..." : "Refresh now"}
        </button>
      </div>

      {(error || data.last_error) && (
        <p className="bg-yellow-900 text-yellow-200 p-3 rounded-lg mb-4 text-sm">
          {error || "FHIR server is busy, showing the last data received. Retrying automatically."}
        </p>
      )}

      <div className="grid grid-cols-2 gap-4 mb-6 max-w-md">
        <div className="bg-slate-800 rounded-xl p-4">
          <p className="text-sm text-slate-400">Live patients</p>
          <p className="text-2xl font-bold text-teal-400">{data.patients}</p>
        </div>
        <div className="bg-slate-800 rounded-xl p-4">
          <p className="text-sm text-slate-400">Live conditions</p>
          <p className="text-2xl font-bold text-teal-400">{data.conditions}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
        <div className="bg-slate-800 rounded-xl p-4">
          <h2 className="font-semibold mb-3">Top conditions (live)</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={data.top_conditions} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                <XAxis type="number" {...axis} />
                <YAxis type="category" dataKey="name" width={140} {...axis} />
                <Tooltip {...tip} />
                <Bar dataKey="value" fill="#6366f1" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="bg-slate-800 rounded-xl p-4">
          <h2 className="font-semibold mb-3">Gender split (live)</h2>
          <div className="h-64">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={data.gender} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} label>
                  {data.gender.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip {...tip} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-slate-800 rounded-xl p-4 overflow-x-auto">
        <h2 className="font-semibold mb-3">Latest patient records from FHIR</h2>
        <table className="w-full text-sm text-left">
          <thead className="text-slate-400">
            <tr><th className="py-2">Name</th><th>Gender</th><th>Birth date</th><th>Updated</th></tr>
          </thead>
          <tbody>
            {data.latest_patients.map((p, i) => (
              <tr key={i} className="border-t border-slate-700">
                <td className="py-2">{p.name}</td>
                <td>{p.gender ?? "-"}</td>
                <td>{p.birth_date ?? "-"}</td>
                <td>{p.last_updated ? new Date(p.last_updated).toLocaleString() : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}