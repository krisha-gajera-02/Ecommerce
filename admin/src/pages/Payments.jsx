import { useEffect, useState } from "react";
import { getPayments } from "../api";

const STATUS_COLORS = {
  success:  { bg: "#dcfce7", color: "#166534" },
  failed:   { bg: "#fee2e2", color: "#991b1b" },
  refunded: { bg: "#e0f2fe", color: "#0369a1" },
  pending:  { bg: "#fef9c3", color: "#854d0e" },
};

const Payments = () => {
  const [payments, setPayments] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    getPayments()
      .then((res) => setPayments(res.data))
      .catch(() => setError("Failed to load payments."));
  }, []);

  const th = { padding: "12px 16px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
  const td = { padding: "12px 16px" };

  return (
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 24 }}>Payments</h2>
      {error && <div style={{ color: "red" }}>{error}</div>}
      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Payment ID", "Order ID", "User", "Amount", "Payment Status", "Transaction ID", "Date"].map((h) => (
                <th key={h} style={th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {payments.map((p) => {
              const sc = STATUS_COLORS[p.payment_status] || { bg: "#f3f4f6", color: "#374151" };
              return (
                <tr key={p.payment_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                  <td style={{ ...td, fontSize: 12, color: "#6b7280" }}>{p.payment_id.slice(0, 8)}...</td>
                  <td style={{ ...td, fontSize: 12, color: "#6b7280" }}>{p.order_id.slice(0, 8)}...</td>
                  <td style={td}>{p.user_email}</td>
                  <td style={{ ...td, fontWeight: 600 }}>₹{p.amount}</td>
                  <td style={td}>
                    <span style={{ background: sc.bg, color: sc.color, borderRadius: 20, padding: "2px 10px", fontSize: 12, fontWeight: 600 }}>
                      {p.payment_status}
                    </span>
                  </td>
                  <td style={td}>{p.transaction_id}</td>
                  <td style={{ ...td, fontSize: 12 }}>{p.created_at ? new Date(p.created_at).toLocaleDateString() : "-"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {payments.length === 0 && !error && <div style={{ padding: 16, color: "#6b7280" }}>No payments found.</div>}
      </div>
    </div>
  );
};

export default Payments;
