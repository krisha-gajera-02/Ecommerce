import { useEffect, useState } from "react";
import {
  getProducts, getCategories,
  createProduct, updateProduct, deleteProduct,
  addVariant, updateVariant, deleteVariant,
} from "../api";

const emptyProduct = { name: "", description: "", stock_quantity: "", category_id: "", is_active: true };
const emptyVariant = { size: "", color: "", price: "", image: "" };

const inputStyle = { width: "100%", padding: "8px 12px", border: "1px solid #ccc", borderRadius: 8, boxSizing: "border-box", marginBottom: 10 };
const btn = (bg) => ({ background: bg, color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", cursor: "pointer" });

const Products = () => {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(emptyProduct);
  const [newVariants, setNewVariants] = useState([]);
  const [saving, setSaving] = useState(false);

  // Variant editing state
  const [expandedProduct, setExpandedProduct] = useState(null);
  const [editVariant, setEditVariant] = useState(null); // { variant_id, ...fields }
  const [addVariantFor, setAddVariantFor] = useState(null); // product_id
  const [variantForm, setVariantForm] = useState(emptyVariant);

  const load = () =>
    getProducts().then((res) => setProducts(res.data)).catch(() => setError("Failed to load products."));

  useEffect(() => {
    load();
    getCategories().then((res) => setCategories(res.data)).catch(() => {});
  }, []);

  const openAdd = () => { setForm(emptyProduct); setNewVariants([]); setEditId(null); setShowForm(true); };
  const openEdit = (p) => {
    setForm({ name: p.name, description: p.description || "", stock_quantity: p.stock_quantity, category_id: p.category_id || "", is_active: p.is_active });
    setEditId(p.product_id);
    setShowForm(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this product?")) return;
    await deleteProduct(id);
    load();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      if (editId) {
        await updateProduct(editId, {
          name: form.name, description: form.description,
          stock_quantity: parseInt(form.stock_quantity), is_active: form.is_active,
        });
      } else {
        await createProduct({
          name: form.name, description: form.description,
          stock_quantity: parseInt(form.stock_quantity), category_id: form.category_id,
          variants: newVariants.map((v) => ({ ...v, price: parseFloat(v.price) })),
        });
      }
      setShowForm(false);
      load();
    } catch { setError("Failed to save product."); }
    finally { setSaving(false); }
  };

  // Variant handlers
  const handleDeleteVariant = async (vid) => {
    if (!window.confirm("Delete this variant?")) return;
    await deleteVariant(vid);
    load();
  };

  const handleSaveVariant = async (e) => {
    e.preventDefault();
    if (editVariant) {
      await updateVariant(editVariant.variant_id, {
        size: variantForm.size, color: variantForm.color,
        price: parseFloat(variantForm.price), image: variantForm.image,
      });
    } else {
      await addVariant(addVariantFor, {
        size: variantForm.size, color: variantForm.color,
        price: parseFloat(variantForm.price), image: variantForm.image,
      });
    }
    setEditVariant(null);
    setAddVariantFor(null);
    setVariantForm(emptyVariant);
    load();
  };

  const th = { padding: "10px 14px", textAlign: "left", fontSize: 13, fontWeight: 600, color: "#374151" };
  const td = { padding: "10px 14px" };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700 }}>Products</h2>
        <button onClick={openAdd} style={{ background: "#2563eb", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
          + Add Product
        </button>
      </div>
      {error && <div style={{ color: "red", marginBottom: 12 }}>{error}</div>}

      {/* Product Add/Edit Form */}
      {showForm && (
        <div style={{ background: "#fff", borderRadius: 12, padding: 24, marginBottom: 24, boxShadow: "0 2px 8px rgba(0,0,0,0.1)" }}>
          <h3 style={{ fontWeight: 700, marginBottom: 16 }}>{editId ? "Edit Product" : "Add Product"}</h3>
          <form onSubmit={handleSubmit}>
            <input style={inputStyle} placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            <input style={inputStyle} placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            <input style={inputStyle} placeholder="Stock Quantity" type="number" value={form.stock_quantity} onChange={(e) => setForm({ ...form, stock_quantity: e.target.value })} required />
            {!editId && (
              <select style={inputStyle} value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} required>
                <option value="">Select Category</option>
                {categories.map((c) => <option key={c.category_id} value={c.category_id}>{c.name}</option>)}
              </select>
            )}
            {editId && (
              <label style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
                <input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />
                Active
              </label>
            )}
            {!editId && (
              <div style={{ marginBottom: 12 }}>
                <div style={{ fontWeight: 600, marginBottom: 8 }}>Variants</div>
                {newVariants.map((v, i) => (
                  <div key={i} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 2fr auto", gap: 8, marginBottom: 8 }}>
                    <input placeholder="Size" value={v.size} onChange={(e) => setNewVariants((p) => p.map((x, idx) => idx === i ? { ...x, size: e.target.value } : x))} style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                    <input placeholder="Color" value={v.color} onChange={(e) => setNewVariants((p) => p.map((x, idx) => idx === i ? { ...x, color: e.target.value } : x))} style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                    <input placeholder="Price" type="number" value={v.price} onChange={(e) => setNewVariants((p) => p.map((x, idx) => idx === i ? { ...x, price: e.target.value } : x))} style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                    <input placeholder="Image URL" value={v.image} onChange={(e) => setNewVariants((p) => p.map((x, idx) => idx === i ? { ...x, image: e.target.value } : x))} style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                    <button type="button" onClick={() => setNewVariants((p) => p.filter((_, idx) => idx !== i))} style={{ background: "#ef4444", color: "#fff", border: "none", borderRadius: 6, padding: "0 10px", cursor: "pointer" }}>✕</button>
                  </div>
                ))}
                <button type="button" onClick={() => setNewVariants((p) => [...p, { ...emptyVariant }])} style={{ background: "#e5e7eb", border: "none", borderRadius: 6, padding: "6px 14px", cursor: "pointer" }}>
                  + Add Variant
                </button>
              </div>
            )}
            <div style={{ display: "flex", gap: 10 }}>
              <button type="submit" disabled={saving} style={{ background: "#16a34a", color: "#fff", border: "none", borderRadius: 8, padding: "8px 20px", fontWeight: 600, cursor: "pointer" }}>
                {saving ? "Saving..." : "Save"}
              </button>
              <button type="button" onClick={() => setShowForm(false)} style={{ background: "#e5e7eb", border: "none", borderRadius: 8, padding: "8px 20px", cursor: "pointer" }}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      {/* Products Table */}
      <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 2px 8px rgba(0,0,0,0.08)", overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ background: "#f1f5f9" }}>
              {["Name", "Description", "Stock", "Active", "Actions"].map((h) => <th key={h} style={th}>{h}</th>)}
            </tr>
          </thead>
          <tbody>
            {products.map((p) => (
              <>
                <tr key={p.product_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                  <td style={td}><strong>{p.name}</strong></td>
                  <td style={{ ...td, fontSize: 12, color: "#6b7280", maxWidth: 200 }}>{p.description}</td>
                  <td style={td}>{p.stock_quantity}</td>
                  <td style={td}>
                    <span style={{ background: p.is_active ? "#dcfce7" : "#fee2e2", color: p.is_active ? "#16a34a" : "#dc2626", borderRadius: 20, padding: "2px 10px", fontSize: 12, fontWeight: 600 }}>
                      {p.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td style={{ ...td, display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <button onClick={() => openEdit(p)} style={btn("#f59e0b")}>Edit</button>
                    <button onClick={() => handleDelete(p.product_id)} style={btn("#ef4444")}>Delete</button>
                    <button
                      onClick={() => setExpandedProduct(expandedProduct === p.product_id ? null : p.product_id)}
                      style={btn("#6366f1")}
                    >
                      {expandedProduct === p.product_id ? "Hide Variants" : `Variants (${p.variants.length})`}
                    </button>
                  </td>
                </tr>

                {/* Variants sub-table */}
                {expandedProduct === p.product_id && (
                  <tr key={`${p.product_id}-variants`}>
                    <td colSpan={5} style={{ padding: "0 24px 16px 40px", background: "#f8fafc" }}>
                      <div style={{ marginTop: 12 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                          <strong style={{ fontSize: 13 }}>Variants</strong>
                          <button
                            onClick={() => { setAddVariantFor(p.product_id); setEditVariant(null); setVariantForm(emptyVariant); }}
                            style={{ background: "#2563eb", color: "#fff", border: "none", borderRadius: 6, padding: "4px 12px", fontSize: 12, cursor: "pointer" }}
                          >
                            + Add Variant
                          </button>
                        </div>

                        {/* Add/Edit variant inline form */}
                        {(addVariantFor === p.product_id || (editVariant && products.find(pr => pr.variants.some(v => v.variant_id === editVariant.variant_id))?.product_id === p.product_id)) && (
                          <form onSubmit={handleSaveVariant} style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 2fr auto", gap: 8, marginBottom: 12 }}>
                            <input placeholder="Size" value={variantForm.size} onChange={(e) => setVariantForm({ ...variantForm, size: e.target.value })} required style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                            <input placeholder="Color" value={variantForm.color} onChange={(e) => setVariantForm({ ...variantForm, color: e.target.value })} required style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                            <input placeholder="Price" type="number" value={variantForm.price} onChange={(e) => setVariantForm({ ...variantForm, price: e.target.value })} required style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                            <input placeholder="Image URL" value={variantForm.image} onChange={(e) => setVariantForm({ ...variantForm, image: e.target.value })} style={{ padding: 8, border: "1px solid #ccc", borderRadius: 6 }} />
                            <div style={{ display: "flex", gap: 4 }}>
                              <button type="submit" style={{ background: "#16a34a", color: "#fff", border: "none", borderRadius: 6, padding: "0 10px", cursor: "pointer" }}>✓</button>
                              <button type="button" onClick={() => { setEditVariant(null); setAddVariantFor(null); }} style={{ background: "#6b7280", color: "#fff", border: "none", borderRadius: 6, padding: "0 10px", cursor: "pointer" }}>✕</button>
                            </div>
                          </form>
                        )}

                        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                          <thead>
                            <tr style={{ background: "#e2e8f0" }}>
                              {["Size", "Color", "Price", "Image", "Actions"].map((h) => (
                                <th key={h} style={{ padding: "6px 10px", textAlign: "left", fontWeight: 600 }}>{h}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {p.variants.map((v) => (
                              <tr key={v.variant_id} style={{ borderTop: "1px solid #e5e7eb" }}>
                                <td style={{ padding: "6px 10px" }}>{v.size}</td>
                                <td style={{ padding: "6px 10px" }}>{v.color}</td>
                                <td style={{ padding: "6px 10px" }}>₹{v.price}</td>
                                <td style={{ padding: "6px 10px" }}>
                                  {v.image ? <img src={v.image} alt="" style={{ width: 36, height: 36, objectFit: "contain" }} /> : "-"}
                                </td>
                                <td style={{ padding: "6px 10px", display: "flex", gap: 6 }}>
                                  <button
                                    onClick={() => { setEditVariant(v); setAddVariantFor(null); setVariantForm({ size: v.size, color: v.color, price: v.price, image: v.image || "" }); }}
                                    style={btn("#f59e0b")}
                                  >Edit</button>
                                  <button onClick={() => handleDeleteVariant(v.variant_id)} style={btn("#ef4444")}>Delete</button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                        {p.variants.length === 0 && <div style={{ color: "#6b7280", fontSize: 13, marginTop: 8 }}>No variants.</div>}
                      </div>
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
        {products.length === 0 && <div style={{ padding: 16, color: "#6b7280" }}>No products found.</div>}
      </div>
    </div>
  );
};

export default Products;
