import { useEffect, useState } from "react";
import axios from "axios";

const API = "http://127.0.0.1:8000/api";

const SEX = [[0, "Female"], [1, "Male"]];
const YESNO = [[0, "No"], [1, "Yes"]];

const FIELDS = [
  { key: "age", label: "Age (years)", def: 54 },
  { key: "sex", label: "Sex", def: 1, options: SEX },
  { key: "cp", label: "Chest pain type", def: 3, options: [[1, "Typical angina"], [2, "Atypical angina"], [3, "Non-anginal pain"], [4, "Asymptomatic"]] },
  { key: "trestbps", label: "Resting blood pressure (mm Hg)", def: 130 },
  { key: "chol", label: "Cholesterol (mg/dl)", def: 240 },
  { key: "fbs", label: "Fasting blood sugar above 120 mg/dl", def: 0, options: YESNO },
  { key: "restecg", label: "Resting ECG", def: 0, options: [[0, "Normal"], [1, "ST-T abnormality"], [2, "Left ventricular hypertrophy"]] },
  { key: "thalach", label: "Max heart rate achieved", def: 150 },
  { key: "exang", label: "Exercise-induced angina", def: 0, options: YESNO },
  { key: "oldpeak", label: "ST depression (oldpeak)", def: 1.0, step: 0.1 },
  { key: "slope", label: "Slope of ST segment", def: 2, options: [[1, "Upsloping"], [2, "Flat"], [3, "Downsloping"]] },
  { key: "ca", label: "Major vessels colored (0-3)", def: 0, options: [["", "Unknown"], [0, "0"], [1, "1"], [2, "2"], [3, "3"]] },
  { key: "thal", label: "Thalassemia test", def: 3, options: [["", "Unknown"], [3, "Normal"], [6, "Fixed defect"], [7, "Reversible defect"]] },
];

const LEVEL = {
  Low: { text: "text-green-400", bar: "bg-green-500" },
  Moderate: { text: "text-amber-400", bar: "bg-amber-500" },
  High: { text: "text-red-400", bar: "bg-red-500" },
};

const input = "w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2 text-sm";

export default function Predict() {
  const [form, setForm] = useState(Object.fromEntries(FIELDS.map((f) => [f.key, f.def])));
  const [result, setResult] = useState(null);
  const [info, setInfo] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    axios.get(`${API}/predict/info`).then((r) => setInfo(r.data)).catch(() => {});
  }, []);

  const submit = async () => {
    setError("");
    const payload = {};
    for (const f of FIELDS) {
      const v = form[f.key];
      if (v === "" && !["ca", "thal"].includes(f.key)) {
        setError(`Please fill in: ${f.label}`);
        return;
      }
      payload[f.key] = v === "" ? null : Number(v);
    }
    setBusy(true);
    try {
      const r = await axios.post(`${API}/predict`, payload);
      setResult(r.data);
    } catch (e) {
      setResult(null);
      setError(e.response?.status === 503 ? e.response.data.detail : "Please check the values and try again.");
    }
    setBusy(false);
  };

  const style = result ? LEVEL[result.level] : null;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-slate-800 rounded-xl p-5">
        <h2 className="font-semibold mb-4">Patient details</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {FIELDS.map((f) => (
            <label key={f.key} className="text-sm text-slate-300">
              {f.label}
              {f.options ? (
                <select className={`${input} mt-1`} value={form[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}>
                  {f.options.map(([v, t]) => <option key={t} value={v}>{t}</option>)}
                </select>
              ) : (
                <input type="number" step={f.step || 1} className={`${input} mt-1`} value={form[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} />
              )}
            </label>
          ))}
        </div>
        {error && <p className="bg-red-900 text-red-200 p-3 rounded-lg mt-4 text-sm">{error}</p>}
        <button onClick={submit} disabled={busy}
          className="mt-5 px-5 py-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:opacity-50">
          {busy ? "Calculating..." : "Predict risk"}
        </button>
      </div>

      <div className="space-y-6">
        <div className="bg-slate-800 rounded-xl p-5">
          <h2 className="font-semibold mb-4">Result</h2>
          {!result && <p className="text-slate-400 text-sm">Enter the details and click "Predict risk".</p>}
          {result && (
            <>
              <p className={`text-5xl font-bold ${style.text}`}>{result.risk_percent}%</p>
              <p className={`mt-1 font-semibold ${style.text}`}>{result.level} risk of heart disease</p>
              <div className="h-3 bg-slate-700 rounded-full mt-4 overflow-hidden">
                <div className={`h-full ${style.bar}`} style={{ width: `${result.risk_percent}%` }} />
              </div>
              <h3 className="font-semibold mt-5 mb-2 text-sm">What influenced this result</h3>
              <ul className="space-y-1 text-sm">
                {result.top_factors.map((f) => (
                  <li key={f.feature} className="flex justify-between border-b border-slate-700 py-1">
                    <span>{f.label} = {f.value}</span>
                    <span className={f.effect > 0 ? "text-red-400" : "text-green-400"}>
                      {f.effect > 0 ? "raises" : "lowers"} risk by {Math.abs(f.effect)} pts
                    </span>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-slate-400 mt-4">Model: {result.model}. {result.disclaimer}</p>
            </>
          )}
        </div>

        {info && (
          <div className="bg-slate-800 rounded-xl p-5 overflow-x-auto">
            <h2 className="font-semibold mb-1">Model comparison</h2>
            <p className="text-xs text-slate-400 mb-3">
              Trained on {info.train_rows} patients, tested on {info.test_rows}. Selected: {info.best_model}
            </p>
            <table className="w-full text-sm text-left">
              <thead className="text-slate-400">
                <tr><th className="py-1">Model</th><th>Accuracy</th><th>Recall</th><th>ROC-AUC</th></tr>
              </thead>
              <tbody>
                {info.results.map((m) => (
                  <tr key={m.model} className={`border-t border-slate-700 ${m.model === info.best_model ? "text-teal-400 font-semibold" : ""}`}>
                    <td className="py-1">{m.model}</td><td>{m.accuracy}</td><td>{m.recall}</td><td>{m.roc_auc}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}