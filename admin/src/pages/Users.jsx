import { useEffect, useState } from "react";
import { getUsers, createUser, updateUser, deleteUser } from "../api";

const emptyForm = { full_name: "", email: "", mobile_no: "", password: "" };
const inputStyle = { width: "100%", padding: "8px 12px", border: "1px solid #ccc", borderRadius: 8, boxSizing: "border-box", marginBottom: 10 };
const btn = (bg) => ({ background: bg, color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", cursor: "pointer" });
const th = { padding: "12px 16px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
const td = { padding: "12px 16px" };

const Users = () => {
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);

  const load = () =>
    getUsers().then((res) => setUsers(res.data)).catch(() => setError("Failed to load users."));

  useEffect(() => { load(); }, []);

  const openAdd = () => { setForm(emptyForm); setEditId(null); setShowForm(true); setError(""); };

  const openEdit = (u) => {
    setForm({ full_name: u.full_name, email: u.email, mobile_no: u.mobile_no, password: "" });
    setEditId(u.user_id);
    setShowForm(true);
    setError("");
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this user?")) return;
    try {
      await deleteUser(id);
      setSuccess("User deleted successfully.");
      setError("");
      load();
    } catch (err) {
      const status = err?.response?.status;
      if (status === 401 || status === 403) {
        setError("Session expired. Please log out and log in again.");
      } else {
        setError(err?.response?.data?.detail || "Failed to delete user.");
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      if (editId) {
        const payload = { full_name: form.full_name, mobile_no: form.mobile_no };
        if (form.password) payload.password = form.password;
        await updateUser(editId, payload);
      } else {
        await createUser(form);
      }
      setShowForm(false);
      setEditId(null);
      setForm(emptyForm);
      setSuccess(editId ? "User updated successfully." : "User created successfully.");
      setError("");
      load();
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to save user.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700 }}>Users</h2>
        <button onClick={openAdd} style={{ background: "#2563eb", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
          + Add User
        </button>
      </div>

      {error && <div style={{ color: "red", marginBottom: 12 }}>{error}</div>}
      {success && <div style={{ color: "green", marginBottom: 12 }}>{success}</div>}

      {/* Add / Edit Form */}
      {showForm && (
        <div style={{ background: "#fff", borderRadius: 12, padding: 24, marginBottom: 24, boxShadow: "0 2px 8px rgba(0,0,0,0.1)" }}>
          <h3 style={{ fontWeight: 700, marginBottom: 16 }}>{editId ? "Edit User" : "Add User"}</h3>
          <form onSubmit={handleSubmit}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Full Name *</label>
                <input style={inputStyle} placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Email {!editId && "*"}</label>
                <input style={{ ...inputStyle, background: editId ? "#f3f4f6" : "#fff" }} placeholder="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required={!editId} disabled={!!editId} />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>Mobile No *</label>
                <input style={inputStyle} placeholder="10-digit mobile" value={form.mobile_no} onChange={(e) => setForm({ ...form, mobile_no: e.target.value })} required />
              </div>
              <div>
                <label style={{ fontSize: 13, fontWeight: 600 }}>{editId ? "New Password (leave blank to keep)" : "Password *"}</label>
                <input style={inputStyle} placeholder={editId ? "Leave blank to keep current" : "Password"} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required={!editId} />
              </div>
            </div>
            <div style={{ display: "flex", gap: 10, marginTop: 4 }}>
              <button type="submit" disabled={saving} style={{ background: "#16a34a", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
                {saving ? "Saving..." : "Save"}
              </button>
              <button type="button" onClick={() => { setShowForm(false); setEditId(null); setForm(emptyForm); }} style={{ background: "#e5e7eb", border: "none", borderRadius: 8, padding: "8px 20px", cursor: "pointer" }}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Users Table */}
      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Full Name", "Email", "Mobile", "Actions"].map((h) => <th key={h} style={th}>{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.user_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                <td style={td}>{u.full_name}</td>
                <td style={td}>{u.email}</td>
                <td style={td}>{u.mobile_no}</td>
                <td style={{ ...td, display: "flex", gap: 8 }}>
                  <button onClick={() => openEdit(u)} style={btn("#f59e0b")}>Edit</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {users.length === 0 && !error && <div style={{ padding: 16, color: "#6b7280" }}>No users found.</div>}
      </div>
    </div>
  );
};

export default Users;
