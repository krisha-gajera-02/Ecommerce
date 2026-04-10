import { useEffect, useState } from "react";
import { getOrders, updateOrderStatus, deleteOrder } from "../api";

const STATUS_COLORS = {
  pending: { bg: "#fef9c3", color: "#854d0e" },
  success: { bg: "#dcfce7", color: "#166534" },
  completed: { bg: "#dbeafe", color: "#1e40af" },
  cancelled: { bg: "#fee2e2", color: "#991b1b" },
};

const Orders = () => {
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState("");

  const load = () =>
    getOrders()
      .then((res) => setOrders(res.data))
      .catch(() => setError("Failed to load orders."));

  useEffect(() => { load(); }, []);

  const handleStatusChange = async (id, status) => {
    await updateOrderStatus(id, status);
    load();
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this order?")) return;
    await deleteOrder(id);
    load();
  };

  const th = { padding: "12px 16px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
  const td = { padding: "12px 16px" };

  return (
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 24 }}>Orders</h2>
      {error && <div style={{ color: "red" }}>{error}</div>}
      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Order ID", "User", "Amount", "Items", "Date", "Status", "Action"].map((h) => (
                <th key={h} style={th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {orders.map((o) => {
              const sc = STATUS_COLORS[o.order_status] || { bg: "#f3f4f6", color: "#374151" };
              return (
                <tr key={o.order_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                  <td style={{ ...td, fontSize: 12, color: "#6b7280" }}>{o.order_id.slice(0, 8)}...</td>
                  <td style={td}>{o.user_email}</td>
                  <td style={{ ...td, fontWeight: 600 }}>₹{o.total_amount}</td>
                  <td style={td}>{o.items_count}</td>
                  <td style={{ ...td, fontSize: 12 }}>{o.created_at ? new Date(o.created_at).toLocaleDateString() : "-"}</td>
                  <td style={td}>
                    <span style={{ background: sc.bg, color: sc.color, borderRadius: 20, padding: "2px 10px", fontSize: 12, fontWeight: 600 }}>
                      {o.order_status}
                    </span>
                  </td>
                  <td style={td}>
                    <button
                      onClick={() => handleDelete(o.order_id)}
                      style={{ background: "#ef4444", color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", cursor: "pointer" }}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {orders.length === 0 && !error && <div style={{ padding: 16, color: "#6b7280" }}>No orders found.</div>}
      </div>
    </div>
  );
};

export default Orders;
