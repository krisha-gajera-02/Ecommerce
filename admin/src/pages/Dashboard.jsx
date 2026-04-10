import { useEffect, useState } from "react";
import { getDashboard } from "../api";

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getDashboard()
      .then((res) => setStats(res.data))
      .catch(() => setError("Failed to load dashboard."));
  }, []);

  const cards = stats
    ? [
        { label: "Total Users", value: stats.total_users, color: "#2563eb" },
        { label: "Total Products", value: stats.total_products, color: "#16a34a" },
        { label: "Total Orders", value: stats.total_orders, color: "#d97706" },
        { label: "Total Revenue", value: `₹${stats.total_revenue.toFixed(2)}`, color: "#7c3aed" },
      ]
    : [];

  return (
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 24 }}>Dashboard</h2>
      {error && <div style={{ color: "red" }}>{error}</div>}
      {!stats && !error && <div>Loading...</div>}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 20 }}>
        {cards.map((c) => (
          <div key={c.label} style={{ background: "#fff", borderRadius: 12, padding: 24, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", borderTop: `4px solid ${c.color}` }}>
            <div style={{ fontSize: 13, color: "#6b7280", marginBottom: 8 }}>{c.label}</div>
            <div style={{ fontSize: 28, fontWeight: 700, color: c.color }}>{c.value}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default Dashboard;
