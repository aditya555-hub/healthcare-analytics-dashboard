import LiveMonitor from "./LiveMonitor";
import Predict from "./Predict";
import Login from "./Login";
import { useEffect, useState } from "react";
import axios from "axios";
import {
  ResponsiveContainer, LineChart, Line, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";

const API = "http://127.0.0.1:8000/api";
const COLORS = ["#14b8a6", "#6366f1", "#f59e0b", "#ef4444", "#10b981", "#3b82f6"];
const tip = { contentStyle: { background: "#1e293b", border: "none", borderRadius: 8, color: "#fff" } };
const axis = { stroke: "#94a3b8", fontSize: 12 };
const fmt = (n) => (n == null ? "-" : Number(n).toLocaleString("en-US"));

function Kpi({ label, value }) {
  return (
    <div className="bg-slate-800 rounded-xl p-4">
      <p className="text-sm text-slate-400">{label}</p>
      <p className="text-2xl font-bold text-teal-400 mt-1">{value}</p>
    </div>
  );
}

function Panel({ title, children, className = "" }) {
  return (
    <div className={`bg-slate-800 rounded-xl p-4 ${className}`}>
      <h2 className="font-semibold mb-3">{title}</h2>
      <div className="h-64">{children}</div>
    </div>
  );
}

function Donut({ data }) {
  return (
    <ResponsiveContainer>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} label>
          {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
        </Pie>
        <Tooltip {...tip} />
      </PieChart>
    </ResponsiveContainer>
  );
}

function Select({ label, value, options, onChange }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-sm"
    >
      <option value="">{label}: All</option>
      {options.map((o) => <option key={o} value={o}>{o}</option>)}
    </select>
  );
}

function Analytics() {
  const [options, setOptions] = useState({ conditions: [], years: [], genders: [] });
  const [filters, setFilters] = useState({ condition: "", year: "", gender: "" });
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    axios.get(`${API}/analytics/filters`).then((r) => setOptions(r.data)).catch(() => setError("Backend not reachable"));
  }, []);

  useEffect(() => {
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== ""));
    axios.get(`${API}/analytics/overview`, { params })
      .then((r) => { setData(r.data); setError(""); })
      .catch(() => setError("Could not load data. Is the backend running?"));
  }, [filters]);

  const set = (key) => (value) => setFilters((f) => ({ ...f, [key]: value }));

  return (
    <div className="min-h-screen bg-slate-900 text-white p-6">
      <header className="mb-6">
        <h1 className="text-3xl font-bold text-teal-400">Healthcare Analytics Dashboard</h1>
        <p className="text-slate-400 text-sm">Historical admissions analysis (synthetic dataset)</p>
      </header>

      <div className="flex flex-wrap gap-3 mb-6">
        <Select label="Condition" value={filters.condition} options={options.conditions} onChange={set("condition")} />
        <Select label="Year" value={filters.year} options={options.years} onChange={set("year")} />
        <Select label="Gender" value={filters.gender} options={options.genders} onChange={set("gender")} />
        <button
          onClick={() => setFilters({ condition: "", year: "", gender: "" })}
          className="px-3 py-2 text-sm rounded-lg bg-teal-600 hover:bg-teal-500"
        >
          Reset
        </button>
      </div>

      {error && <p className="bg-red-900 text-red-200 p-3 rounded-lg mb-4">{error}</p>}
      {!data && !error && <p className="text-slate-400">Loading...</p>}

      {data && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
            <Kpi label="Total admissions" value={fmt(data.kpis.total_admissions)} />
            <Kpi label="Average age" value={data.kpis.avg_age ?? "-"} />
            <Kpi label="Avg stay (days)" value={data.kpis.avg_stay ?? "-"} />
            <Kpi label="Avg bill" value={`$${fmt(data.kpis.avg_bill)}`} />
            <Kpi label="Total billing" value={`$${fmt(data.kpis.total_billing)}`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Panel title="Admissions over time" className="lg:col-span-2">
              <ResponsiveContainer>
                <LineChart data={data.trend}>
                  <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                  <XAxis dataKey="period" {...axis} minTickGap={30} />
                  <YAxis {...axis} />
                  <Tooltip {...tip} />
                  <Line type="monotone" dataKey="admissions" stroke="#14b8a6" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </Panel>

            <Panel title="Cases by medical condition">
              <ResponsiveContainer>
                <BarChart data={data.by_condition}>
                  <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                  <XAxis dataKey="name" {...axis} />
                  <YAxis {...axis} />
                  <Tooltip {...tip} />
                  <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </Panel>

            <Panel title="Patients by age group">
              <ResponsiveContainer>
                <BarChart data={data.by_age_group}>
                  <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                  <XAxis dataKey="name" {...axis} />
                  <YAxis {...axis} />
                  <Tooltip {...tip} />
                  <Bar dataKey="value" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </Panel>

            <Panel title="Insurance providers"><Donut data={data.by_insurance} /></Panel>
            <Panel title="Admission type"><Donut data={data.by_admission_type} /></Panel>
          </div>
        </>
      )}
    </div>
  );
}



const TABS = [
  ["analytics", "Analytics", ["admin", "doctor", "analyst"]],
  ["live", "Live Monitor", ["admin", "doctor", "analyst"]],
  ["predict", "Risk Prediction", ["admin", "doctor"]],
];

export default function App() {
  const [session, setSession] = useState(() => {
    const saved = localStorage.getItem("session");
    if (!saved) return null;
    const s = JSON.parse(saved);
    axios.defaults.headers.common.Authorization = `Bearer ${s.token}`;
    return s;
  });
  const [tab, setTab] = useState("analytics");

  const logout = () => {
    localStorage.removeItem("session");
    delete axios.defaults.headers.common.Authorization;
    setSession(null);
  };

  const login = (data) => {
    const s = { token: data.access_token, username: data.username, role: data.role };
    localStorage.setItem("session", JSON.stringify(s));
    axios.defaults.headers.common.Authorization = `Bearer ${s.token}`;
    setSession(s);
    setTab("analytics");
  };

  // If the session expires, go back to the login page
  useEffect(() => {
    const id = axios.interceptors.response.use(
      (r) => r,
      (err) => {
        if (err.response?.status === 401 && !err.config.url.includes("/auth/login")) logout();
        return Promise.reject(err);
      }
    );
    return () => axios.interceptors.response.eject(id);
  }, []);

  const exportCsv = async () => {
    const r = await axios.get("http://127.0.0.1:8000/api/export/admissions.csv", { responseType: "blob" });
    const url = URL.createObjectURL(r.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "admissions_export.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!session) return <Login onLogin={login} />;

  const canExport = ["admin", "analyst"].includes(session.role);

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      <div className="flex flex-wrap items-center gap-2 px-6 pt-6">
        {TABS.filter(([, , roles]) => roles.includes(session.role)).map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`px-4 py-2 rounded-lg text-sm ${tab === key ? "bg-teal-600" : "bg-slate-800 hover:bg-slate-700"}`}
          >
            {label}
          </button>
        ))}
        <div className="ml-auto flex items-center gap-3 text-sm">
          {canExport && (
            <button onClick={exportCsv} className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700">
              Export CSV
            </button>
          )}
          <span className="text-slate-400">{session.username} ({session.role})</span>
          <button onClick={logout} className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700">
            Logout
          </button>
        </div>
      </div>
      {tab === "analytics" && <Analytics />}
      {tab === "live" && <div className="p-6"><LiveMonitor /></div>}
      {tab === "predict" && <div className="p-6"><Predict /></div>}
    </div>
  );
}