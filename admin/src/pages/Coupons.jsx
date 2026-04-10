import { useEffect, useState } from "react";
import { getCoupons, createCoupon, updateCoupon, deleteCoupon } from "../api";

const empty = {
  code: "", discount_type: "percentage", discount_value: "",
  min_order_amount: "", max_discount_amount: "", usage_limit: "",
  valid_from: "", valid_until: "",
};

const inputStyle = { width: "100%", padding: "8px 12px", border: "1px solid #ccc", borderRadius: 8, boxSizing: "border-box", marginBottom: 10 };
const btn = (bg) => ({ background: bg, color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", cursor: "pointer" });
const th = { padding: "12px 16px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
const td = { padding: "12px 16px" };

const Coupons = () => {
  const [coupons, setCoupons] = useState([]);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(empty);
  const [saving, setSaving] = useState(false);

  const load = () =>
    getCoupons().then((res) => setCoupons(res.data)).catch(() => setError("Failed to load coupons."));

  useEffect(() => { load(); }, []);

  const openAdd = () => { setForm(empty); setEditId(null); setShowForm(true); };

  const openEdit = (c) => {
    setForm({
      code: c.code,
      discount_type: c.discount_type,
      discount_value: c.discount_value,
      min_order_amount: c.min_order_amount,
      max_discount_amount: c.max_discount_amount || "",
      usage_limit: c.usage_limit || "",
      valid_from: c.valid_from ? c.valid_from.slice(0, 16) : "",
      valid_until: c.valid_until ? c.valid_until.slice(0, 16) : "",
    });
    setEditId(c.coupon_id);
    setShowForm(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this coupon?")) return;
    await deleteCoupon(id);
    load();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = {
        ...form,
        discount_value: parseFloat(form.discount_value),
        min_order_amount: parseFloat(form.min_order_amount),
        max_discount_amount: form.max_discount_amount ? parseFloat(form.max_discount_amount) : null,
        usage_limit: form.usage_limit ? parseInt(form.usage_limit) : null,
        valid_from: form.valid_from || null,
        valid_until: form.valid_until || null,
      };
      if (editId) await updateCoupon(editId, payload);
      else await createCoupon(payload);
      setShowForm(false);
      setEditId(null);
      load();
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to save coupon.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700 }}>Coupons</h2>
        <button onClick={openAdd} style={{ background: "#2563eb", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
          + Add Coupon
        </button>
      </div>

      {error && <div style={{ color: "red", marginBottom: 12 }}>{error}</div>}

      {showForm && (
        <div style={{ background: "#fff", borderRadius: 12, padding: 24, marginBottom: 24, boxShadow: "0 2px 8px rgba(0,0,0,0.1)" }}>
          <h3 style={{ fontWeight: 700, marginBottom: 16 }}>{editId ? "Edit Coupon" : "Add Coupon"}</h3>
          <form onSubmit={handleSubmit}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Code *</label>
                <input style={inputStyle} placeholder="e.g. SAVE20" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} required />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Discount Type *</label>
                <select style={inputStyle} value={form.discount_type} onChange={(e) => setForm({ ...form, discount_type: e.target.value })}>
                  <option value="percentage">Percentage (%)</option>
                  <option value="flat">Flat (₹)</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Discount Value *</label>
                <input style={inputStyle} type="number" placeholder="e.g. 20" value={form.discount_value} onChange={(e) => setForm({ ...form, discount_value: e.target.value })} required />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Min Order Amount *</label>
                <input style={inputStyle} type="number" placeholder="e.g. 500" value={form.min_order_amount} onChange={(e) => setForm({ ...form, min_order_amount: e.target.value })} required />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Max Discount Amount</label>
                <input style={inputStyle} type="number" placeholder="Optional" value={form.max_discount_amount} onChange={(e) => setForm({ ...form, max_discount_amount: e.target.value })} />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Usage Limit</label>
                <input style={inputStyle} type="number" placeholder="Optional" value={form.usage_limit} onChange={(e) => setForm({ ...form, usage_limit: e.target.value })} />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Valid From</label>
                <input style={inputStyle} type="datetime-local" value={form.valid_from} onChange={(e) => setForm({ ...form, valid_from: e.target.value })} />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Valid Until</label>
                <input style={inputStyle} type="datetime-local" value={form.valid_until} onChange={(e) => setForm({ ...form, valid_until: e.target.value })} />
              </div>
            </div>
            <div style={{ display: "flex", gap: 10, marginTop: 4 }}>
              <button type="submit" disabled={saving} style={{ background: "#16a34a", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
                {saving ? "Saving..." : "Save"}
              </button>
              <button type="button" onClick={() => { setShowForm(false); setEditId(null); }} style={{ background: "#e5e7eb", border: "none", borderRadius: 8, padding: "8px 20px", cursor: "pointer" }}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Code", "Type", "Value", "Min Order", "Max Discount", "Usage", "Valid From", "Valid Until", "Actions"].map((h) => (
                <th key={h} style={th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {coupons.map((c) => (
              <tr key={c.coupon_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                <td style={{ ...td, fontWeight: 700 }}>{c.code}</td>
                <td style={td}>
                  <span style={{ background: c.discount_type === "percentage" ? "#dbeafe" : "#dcfce7", color: c.discount_type === "percentage" ? "#1e40af" : "#166534", borderRadius: 20, padding: "2px 10px", fontSize: 12, fontWeight: 600 }}>
                    {c.discount_type}
                  </span>
                </td>
                <td style={td}>{c.discount_type === "percentage" ? `${c.discount_value}%` : `₹${c.discount_value}`}</td>
                <td style={td}>₹{c.min_order_amount}</td>
                <td style={td}>{c.max_discount_amount ? `₹${c.max_discount_amount}` : "-"}</td>
                <td style={td}>{c.used_count}{c.usage_limit ? ` / ${c.usage_limit}` : ""}</td>
                <td style={{ ...td, fontSize: 12 }}>{c.valid_from ? new Date(c.valid_from).toLocaleDateString() : "-"}</td>
                <td style={{ ...td, fontSize: 12 }}>{c.valid_until ? new Date(c.valid_until).toLocaleDateString() : "-"}</td>
                <td style={{ ...td, display: "flex", gap: 6 }}>
                  <button onClick={() => openEdit(c)} style={btn("#f59e0b")}>Edit</button>
                  <button onClick={() => handleDelete(c.coupon_id)} style={btn("#ef4444")}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {coupons.length === 0 && !error && <div style={{ padding: 16, color: "#6b7280" }}>No coupons found.</div>}
      </div>
    </div>
  );
};

export default Coupons;
