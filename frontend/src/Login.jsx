import { useState } from "react";
import axios from "axios";

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const r = await axios.post("http://127.0.0.1:8000/api/auth/login", { username, password });
      onLogin(r.data);
    } catch (err) {
      setError(err.response?.status === 401 ? "Incorrect username or password" : "Backend not reachable");
    }
    setBusy(false);
  };

  const input = "w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2 mt-1";

  return (
    <div className="min-h-screen bg-slate-900 text-white flex items-center justify-center p-6">
      <form onSubmit={submit} className="bg-slate-800 rounded-xl p-8 w-full max-w-sm">
        <h1 className="text-2xl font-bold text-teal-400">Healthcare Analytics</h1>
        <p className="text-slate-400 text-sm mb-6">Sign in to continue</p>
        <label className="block text-sm text-slate-300 mb-4">
          Username
          <input className={input} value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
        </label>
        <label className="block text-sm text-slate-300 mb-4">
          Password
          <input type="password" className={input} value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="bg-red-900 text-red-200 p-2 rounded-lg mb-4 text-sm">{error}</p>}
        <button disabled={busy} className="w-full py-2 rounded-lg bg-teal-600 hover:bg-teal-500 disabled:opacity-50">
          {busy ? "Signing in..." : "Sign in"}
        </button>
        <p className="text-xs text-slate-500 mt-4">Demo users: admin, doctor, analyst</p>
      </form>
    </div>
  );
}