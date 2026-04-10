import { useEffect, useState } from "react";
import { getCategories, createCategory, deleteCategory } from "../api";

const Categories = () => {
  const [categories, setCategories] = useState([]);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = () =>
    getCategories().then((res) => setCategories(res.data)).catch(() => setError("Failed to load categories."));

  useEffect(() => { load(); }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await createCategory(name);
      setName("");
      load();
    } catch { setError("Failed to add category."); }
    finally { setSaving(false); }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this category?")) return;
    await deleteCategory(id);
    load();
  };

  const th = { padding: "12px 16px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
  const td = { padding: "12px 16px" };

  return (
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 24 }}>Categories</h2>
      {error && <div style={{ color: "red", marginBottom: 12 }}>{error}</div>}

      <form onSubmit={handleAdd} style={{ display: "flex", gap: 10, marginBottom: 24 }}>
        <input
          placeholder="Category name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          style={{ flex: 1, padding: "8px 12px", border: "1px solid #ccc", borderRadius: 8 }}
        />
        <button type="submit" disabled={saving} style={{ background: "#2563eb", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
          {saving ? "Adding..." : "+ Add"}
        </button>
      </form>

      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Category ID", "Name", "Action"].map((h) => <th key={h} style={th}>{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {categories.map((c) => (
              <tr key={c.category_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                <td style={{ ...td, fontSize: 12, color: "#6b7280" }}>{c.category_id}</td>
                <td style={td}>{c.name}</td>
                <td style={td}>
                  <button
                    onClick={() => handleDelete(c.category_id)}
                    style={{ background: "#ef4444", color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", cursor: "pointer" }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {categories.length === 0 && !error && <div style={{ padding: 16, color: "#6b7280" }}>No categories found.</div>}
      </div>
    </div>
  );
};

export default Categories;
