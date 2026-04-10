import { useState, useEffect, useRef } from "react";
import { useContext } from "react";
import { AuthContext } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";

// ── Canvas Confetti ────────────────────────────────────────────────
const ConfettiCanvas = ({ active }) => {
  const canvasRef = useRef(null);
  const animRef = useRef(null);

  useEffect(() => {
    if (!active) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;

    const COLORS = ["#a855f7","#ec4899","#facc15","#3b82f6","#22c55e","#f97316","#06b6d4","#f43f5e","#84cc16","#8b5cf6"];
    const pieces = Array.from({ length: 180 }, () => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height - canvas.height,
      w: 6 + Math.random() * 12,
      h: 4 + Math.random() * 7,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      shape: Math.random() > 0.5 ? "rect" : "circle",
      speed: 2.5 + Math.random() * 4,
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 0.25,
      drift: (Math.random() - 0.5) * 2,
      opacity: 1,
    }));

    const draw = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      let alive = false;
      pieces.forEach((p) => {
        if (p.opacity <= 0) return;
        alive = true;
        ctx.save();
        ctx.globalAlpha = p.opacity;
        ctx.translate(p.x, p.y);
        ctx.rotate(p.angle);
        ctx.fillStyle = p.color;
        if (p.shape === "rect") {
          ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
        } else {
          ctx.beginPath();
          ctx.arc(0, 0, p.w / 2, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
        p.y += p.speed;
        p.x += p.drift;
        p.angle += p.spin;
        if (p.y > canvas.height * 0.7) p.opacity -= 0.025;
      });
      if (alive) animRef.current = requestAnimationFrame(draw);
    };

    draw();
    return () => cancelAnimationFrame(animRef.current);
  }, [active]);

  if (!active) return null;
  return (
    <canvas
      ref={canvasRef}
      style={{
        position: "fixed", top: 0, left: 0,
        width: "100vw", height: "100vh",
        pointerEvents: "none", zIndex: 9998,
      }}
    />
  );
};

// ── ProductCard ────────────────────────────────────────────────────
const ProductCard = ({ product }) => {
  const [selectedVariant, setSelectedVariant] = useState(product.variants[0] || null);
  const [showModal, setShowModal] = useState(false);
  const [celebrate, setCelebrate] = useState(false);
  const [toastMsg, setToastMsg] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const { isAuthenticated } = useContext(AuthContext);
  const { addToCart } = useCart();
  const [localStock, setLocalStock] = useState(product.stock_quantity);
  const [outOfStock, setOutOfStock] = useState(product.stock_quantity === 0);

  const triggerCelebration = (name) => {
    setCelebrate(true);
    setToastMsg(name);
    setTimeout(() => setToastMsg(null), 2500);
    setTimeout(() => setCelebrate(false), 3000);
  };

  const showError = (msg) => {
    setErrorMsg(msg);
    setTimeout(() => setErrorMsg(null), 3000);
  };

  const handleAddToCart = async () => {
    if (!isAuthenticated) { showError("Please login to add items to cart."); return; }
    if (!selectedVariant) { showError("Please select a variant."); return; }
    if (localStock === 0) { setOutOfStock(true); return; }
    try {
      const res = await addToCart(product.product_id, selectedVariant.variant_id, 1);
      if (res && res.new_stock_quantity !== undefined) {
        setLocalStock(res.new_stock_quantity);
        if (res.new_stock_quantity === 0) setOutOfStock(true);
      } else {
        setLocalStock((prev) => Math.max(0, prev - 1));
        if (localStock - 1 === 0) setOutOfStock(true);
      }
      triggerCelebration(product.name);
    } catch (error) {
      if (error?.response?.data?.detail?.includes("Stock is not available")) {
        setOutOfStock(true);
        showError("Sorry! Stock is not available at this time.");
      } else {
        showError("Failed to add item to cart.");
      }
    }
  };

  useEffect(() => {
    const handleEscape = (e) => { if (e.key === "Escape") setShowModal(false); };
    document.addEventListener("keydown", handleEscape);
    return () => document.removeEventListener("keydown", handleEscape);
  }, []);

  return (
    <>
      {/* Canvas confetti */}
      <ConfettiCanvas active={celebrate} />

      {/* Centered success message */}
      {toastMsg && (
        <div style={{
          position: "fixed", inset: 0, display: "flex",
          alignItems: "center", justifyContent: "center",
          zIndex: 9999, pointerEvents: "none",
        }}>
          <div style={{
            background: "linear-gradient(135deg,#7c3aed,#ec4899)",
            color: "#fff", borderRadius: 24, padding: "28px 48px",
            textAlign: "center", boxShadow: "0 20px 60px rgba(0,0,0,0.3)",
            animation: "popIn 0.35s cubic-bezier(0.34,1.56,0.64,1) forwards, fadeOut 0.8s 2s ease-in forwards",
          }}>
            <div style={{ fontSize: 48, marginBottom: 8 }}>🎉</div>
            <div style={{ fontSize: 22, fontWeight: 800, marginBottom: 4 }}>Added to Cart!</div>
            <div style={{ fontSize: 15, opacity: 0.9 }}>{toastMsg}</div>
            <style>{`
              @keyframes popIn { from { transform: scale(0.5); opacity: 0; } to { transform: scale(1); opacity: 1; } }
              @keyframes fadeOut { from { opacity: 1; transform: scale(1); } to { opacity: 0; transform: scale(0.85); } }
            `}</style>
          </div>
        </div>
      )}

      {/* Error toast */}
      {errorMsg && (
        <div style={{
          position: "fixed", top: 24, left: "50%", transform: "translateX(-50%)",
          zIndex: 9999, pointerEvents: "none",
          background: "linear-gradient(135deg,#ef4444,#f97316)",
          color: "#fff", borderRadius: 16, padding: "14px 28px",
          fontWeight: 700, fontSize: 15, boxShadow: "0 8px 32px rgba(0,0,0,0.2)",
          animation: "slideDown 0.3s ease forwards, fadeOut 0.8s 2s ease-in forwards",
        }}>
          ⚠️ {errorMsg}
          <style>{`@keyframes slideDown { from { opacity:0; transform: translateX(-50%) translateY(-12px); } to { opacity:1; transform: translateX(-50%) translateY(0); } }`}</style>
        </div>
      )}

      <div className="bg-white rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-500 overflow-hidden border border-gray-100 hover:border-gray-200 transform hover:-translate-y-1 group">
        {/* Product Image */}
        <div className="h-80 bg-gradient-to-br from-blue-50 to-purple-50 flex items-center justify-center overflow-hidden p-6 relative group">
          {selectedVariant?.image ? (
            <img
              src={selectedVariant.image}
              alt={`${product.name} - ${selectedVariant.size} ${selectedVariant.color}`}
              className="max-w-full max-h-full object-contain hover:scale-105 transition-transform duration-500 rounded-xl shadow-md group-hover:shadow-lg cursor-pointer relative z-10"
              onClick={() => selectedVariant?.image && setShowModal(true)}
              onError={(e) => { e.target.style.display = "none"; e.target.nextSibling.style.display = "block"; }}
            />
          ) : null}
          <div className={`text-7xl opacity-20 ${selectedVariant?.image ? "hidden" : ""}`}>📦</div>
          <div className="absolute inset-0 bg-gradient-to-t from-black/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-xl flex items-center justify-center pointer-events-none">
            <div className="bg-white bg-opacity-80 rounded-full p-2">
              <svg className="w-6 h-6 text-gray-700" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0zM10 7v3m0 0v3m0-3h3m-3 0H7" />
              </svg>
            </div>
          </div>
        </div>

        <div className="p-6 space-y-4">
          <h3 className="text-xl font-bold text-gray-800 mb-2 line-clamp-2 leading-tight">{product.name}</h3>
          <p className="text-sm text-gray-600 mb-3 line-clamp-3 leading-relaxed">{product.description}</p>

          <div className="mb-4">
            <p className="text-sm text-gray-500 mb-3 flex items-center">
              <span className={`inline-block w-2 h-2 ${localStock > 0 ? "bg-green-500" : "bg-red-500"} rounded-full mr-2`}></span>
              <span className="font-medium">Stock:</span>&nbsp;{localStock} available
            </p>
          </div>

          {product.variants.length > 1 && (
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">Select Variant:</label>
              <div className="flex flex-wrap gap-3 mb-3">
                {product.variants.map((variant, index) => (
                  <button
                    key={index}
                    onClick={() => setSelectedVariant(variant)}
                    className={`relative p-2 rounded-xl border-2 transition-all duration-300 ${selectedVariant === variant ? "border-blue-500 ring-2 ring-blue-200 bg-blue-50 shadow-lg scale-105" : "border-gray-200 hover:border-gray-300 hover:bg-gray-50 hover:shadow-md"}`}
                    title={`${variant.size} - ${variant.color} - ₹${variant.price}`}
                  >
                    {variant.image ? (
                      <img src={variant.image} alt={`${variant.size} ${variant.color}`} className="w-16 h-16 object-contain rounded-lg border border-gray-200 shadow-sm" onError={(e) => { e.target.style.display = "none"; e.target.nextSibling.style.display = "flex"; }} />
                    ) : null}
                    <div className={`w-16 h-16 bg-gray-100 rounded-lg flex items-center justify-center text-xs text-gray-500 border border-gray-200 ${variant.image ? "hidden" : ""}`}>{variant.size}</div>
                  </button>
                ))}
              </div>
              <div className="text-sm text-gray-600 bg-gray-50 p-2 rounded-lg">
                <div className="flex justify-between items-center">
                  <span>Selected: <strong>{selectedVariant?.size} • {selectedVariant?.color}</strong></span>
                  <span className="text-green-600 font-semibold">₹{selectedVariant?.price}</span>
                </div>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between mb-6 p-4 bg-gradient-to-r from-green-50 to-blue-50 rounded-xl border border-green-100">
            <div className="text-3xl font-bold text-green-600">₹{selectedVariant?.price || "N/A"}</div>
            {product.variants.length === 1 && (
              <div className="text-sm text-gray-500 bg-white px-3 py-1 rounded-full border shadow-sm">
                {product.variants[0].size} • {product.variants[0].color}
              </div>
            )}
          </div>

          <button
            onClick={handleAddToCart}
            disabled={outOfStock}
            className={`w-full bg-gradient-to-r from-blue-500 to-purple-600 text-white py-4 px-4 rounded-xl font-semibold flex items-center justify-center gap-3 shadow-lg transition-all duration-200 ${outOfStock ? "opacity-50 cursor-not-allowed" : "hover:from-blue-600 hover:to-purple-700 hover:shadow-xl transform hover:-translate-y-0.5"}`}
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4m0 0L7 13m0 0l-1.1 5H19M7 13l-1.1 5M9 21h6m-6 0a2 2 0 11-4 0 2 2 0 014 0zm6 0a2 2 0 104 0 2 2 0 01-4 0z" />
            </svg>
            {outOfStock ? "Sorry! Stock is not available at this time." : "Add to Cart"}
          </button>
        </div>
      </div>

      {/* Image Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4" onClick={() => setShowModal(false)}>
          <div className="relative w-full max-w-4xl max-h-[95vh] bg-white rounded-2xl shadow-2xl overflow-hidden" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setShowModal(false)} className="absolute top-4 right-4 z-10 w-12 h-12 bg-white bg-opacity-90 rounded-full flex items-center justify-center text-gray-700 hover:bg-white hover:text-gray-900 transition-all duration-200 shadow-lg">
              <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <div className="flex items-center justify-center p-8">
              <img src={selectedVariant.image} alt={`${product.name}`} className="max-w-full max-h-[900px] rounded-xl shadow-lg" style={{ maxWidth: "850px", maxHeight: "900px" }} />
            </div>
            <div className="px-8 pb-8 text-center bg-gray-50">
              <h3 className="text-2xl font-bold text-gray-800 mb-2">{product.name}</h3>
              <p className="text-lg text-gray-600 mb-3">{selectedVariant.size} • {selectedVariant.color}</p>
              <p className="text-3xl font-bold text-green-600">₹{selectedVariant.price}</p>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default ProductCard;
