import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { adminLogin } from "../api";

const Login = () => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await adminLogin(email, password);
      localStorage.setItem("admin_token", res.data.access_token);
      localStorage.setItem("admin_name", res.data.full_name);
      setTimeout(() => navigate("/dashboard"), 50);
    } catch (err) {
      console.error("Admin login error:", err?.response?.status, err?.response?.data, err?.message);
      if (err?.code === "ECONNABORTED" || err?.message?.includes("timeout")) {
        setError("Server is waking up (free tier). Please wait 30 seconds and try again.");
      } else if (err?.response?.status === 401) {
        setError("Invalid admin credentials.");
      } else if (!err?.response) {
        setError("Cannot reach server. Check your connection.");
      } else {
        setError(err?.response?.data?.detail || "Login failed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "#1e293b", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ background: "#fff", borderRadius: 16, padding: 32, width: 360, boxShadow: "0 4px 24px rgba(0,0,0,0.2)" }}>
        <h1 style={{ textAlign: "center", marginBottom: 24, fontSize: 24, fontWeight: 700 }}>Admin Panel</h1>
        {error && <div style={{ color: "red", marginBottom: 12, textAlign: "center" }}>{error}</div>}
        <form onSubmit={handleSubmit}>
          <input
            type="email"
            placeholder="Admin Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            style={{ width: "100%", padding: "10px 12px", marginBottom: 12, border: "1px solid #ccc", borderRadius: 8, boxSizing: "border-box" }}
          />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            style={{ width: "100%", padding: "10px 12px", marginBottom: 16, border: "1px solid #ccc", borderRadius: 8, boxSizing: "border-box" }}
          />
          <button
            type="submit"
            disabled={loading}
            style={{ width: "100%", padding: "10px 0", background: "#2563eb", color: "#fff", border: "none", borderRadius: 8, fontWeight: 700, fontSize: 16, cursor: "pointer" }}
          >
            {loading ? "Logging in..." : "Login"}
          </button>
          {loading && (
            <p style={{ textAlign: "center", fontSize: 12, color: "#64748b", marginTop: 10 }}>
              Server may take up to 60s to wake up on free tier...
            </p>
          )}
        </form>
      </div>
    </div>
  );
};

export default Login;
