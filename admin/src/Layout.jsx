import { NavLink, useNavigate } from "react-router-dom";

const navItems = [
  { to: "/dashboard", label: "📊 Dashboard" },
  { to: "/categories", label: "🏷️ Categories" },
  { to: "/products", label: "📦 Products" },
  { to: "/orders", label: "🛒 Orders" },
  { to: "/coupons", label: "🎟️ Coupons" },
  { to: "/payments", label: "💳 Payments" },
  { to: "/users", label: "👥 Users" },
];

const Layout = ({ children }) => {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("admin_token");
    localStorage.removeItem("admin_name");
    navigate("/");
  };

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "sans-serif" }}>
      {/* Sidebar */}
      <div style={{ width: 220, background: "#1e293b", color: "#fff", display: "flex", flexDirection: "column" }}>
        <div style={{ padding: "24px 20px", fontSize: 18, fontWeight: 700, borderBottom: "1px solid #334155" }}>
          🛒 Admin Panel
        </div>
        <nav style={{ flex: 1, padding: "16px 0" }}>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              style={({ isActive }) => ({
                display: "block",
                padding: "10px 20px",
                color: isActive ? "#fff" : "#94a3b8",
                background: isActive ? "#2563eb" : "transparent",
                textDecoration: "none",
                fontWeight: isActive ? 600 : 400,
                borderRadius: 6,
                margin: "2px 8px",
              })}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div style={{ padding: 16, borderTop: "1px solid #334155" }}>
          <div style={{ fontSize: 13, color: "#94a3b8", marginBottom: 8 }}>
            {localStorage.getItem("admin_name") || "Admin"}
          </div>
          <button
            onClick={handleLogout}
            style={{ width: "100%", background: "#ef4444", color: "#fff", border: "none", borderRadius: 8, padding: "8px 0", cursor: "pointer", fontWeight: 600 }}
          >
            Logout
          </button>
        </div>
      </div>

      {/* Main content */}
      <div style={{ flex: 1, background: "#f8fafc", padding: 32, overflowY: "auto" }}>
        {children}
      </div>
    </div>
  );
};

export default Layout;
