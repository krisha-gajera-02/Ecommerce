import React, { useState, useEffect, useRef, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { loadStripe } from "@stripe/stripe-js";
import { Elements, PaymentElement, useStripe, useElements } from "@stripe/react-stripe-js";
import { useCart } from "../context/CartContext";
import { placeOrder } from "../api/order.api";
import { OrderProductDescription } from "./OrderSummary.jsx";
import axios from "axios";

const API = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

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
    const pieces = Array.from({ length: 200 }, () => ({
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

// ── Stripe card form ───────────────────────────────────────────────
const CheckoutForm = ({ orderId, finalAmount, onSuccess, onError }) => {
  const stripe = useStripe();
  const elements = useElements();
  const [loading, setLoading] = useState(false);
  const [elementReady, setElementReady] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!stripe || !elements || !elementReady) return;
    setLoading(true);
    onError("");

    try {
      console.log("[PAY] Calling stripe.confirmPayment...");
      const { error, paymentIntent } = await stripe.confirmPayment({
        elements,
        confirmParams: { return_url: window.location.href },
        redirect: "if_required",
      });

      console.log("[PAY] error:", error, "paymentIntent:", paymentIntent);

      if (error) {
        onError(error.message || "Payment failed.");
        return;
      }

      if (paymentIntent?.status === "succeeded") {
        console.log("[PAY] succeeded, intent id:", paymentIntent.id);
        const token = localStorage.getItem("access_token");
        await axios.post(
          `${API}/payments/confirm`,
          { payment_intent_id: paymentIntent.id, order_id: orderId },
          { headers: { Authorization: `Bearer ${token}` } }
        );
        sessionStorage.removeItem("payment_order_id");
        onSuccess();
      } else {
        console.log("[PAY] not succeeded, status:", paymentIntent?.status);
        onError("Payment was not completed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <PaymentElement onReady={() => setElementReady(true)} onLoadError={(e) => onError(e?.error?.message || "Failed to load payment form.")} />
      {!elementReady && (
        <div className="text-center text-gray-400 text-sm py-3">Loading payment form...</div>
      )}
      <button
        type="submit"
        disabled={!stripe || !elementReady || loading}
        className="w-full mt-6 px-6 py-3 bg-gradient-to-r from-green-500 to-blue-500 text-white rounded-lg font-bold shadow disabled:opacity-50"
      >
        {loading ? "Processing..." : !elementReady ? "Loading..." : `Pay ₹${finalAmount.toFixed(2)}`}
      </button>
      <div className="flex justify-start mt-3">
        <button
          type="button"
          onClick={() => {
            sessionStorage.removeItem("payment_order_id");
            window.location.href = "/products";
          }}
          className="px-4 py-2 text-sm text-gray-600 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
        >
          ← Back to Products
        </button>
      </div>
    </form>
  );
};

// ── Main Payment page ──────────────────────────────────────────────
const Payment = () => {
  const { cartItems, getTotalPrice, clearCart, loading } = useCart();
  const navigate = useNavigate();
  const stripePromise = useMemo(() => loadStripe(process.env.REACT_APP_STRIPE_PUBLISHABLE_KEY), []);

  const [clientSecret, setClientSecret] = useState("");
  const [orderId, setOrderId] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const [celebrate, setCelebrate] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const [snapshotTotal, setSnapshotTotal] = useState(0);

  const initRef = useRef(false);


  // Coupon state
  const [availableCoupons, setAvailableCoupons] = useState([]);
  const [couponError, setCouponError] = useState("");
  const [couponApplied, setCouponApplied] = useState(null);
  const [couponLoading, setCouponLoading] = useState(false);

  const selectedAddressId = localStorage.getItem("selected_address_id");
  const userId = localStorage.getItem("user_id");
  const token = localStorage.getItem("access_token");

  // Use snapshotTotal so total doesn't reset to 0 when cart clears after payment
  const originalTotal = snapshotTotal || getTotalPrice();
  const finalAmount = couponApplied ? couponApplied.final_amount : originalTotal;

  useEffect(() => {
    if (initRef.current) return;

    const init = async () => {
      // Wait for cart to finish loading
      if (loading) return;
      if (cartItems.length === 0) {
        setError("Your cart is empty. Please add items before proceeding.");
        setInitializing(false);
        return;
      }
      if (!selectedAddressId || !userId) {
        setError("Missing address or user. Please go back and try again.");
        setInitializing(false);
        return;
      }

      // Lock immediately — before any await — so no re-render can trigger a second run
      initRef.current = true;
      setSnapshotTotal(getTotalPrice());

      try {
        sessionStorage.removeItem("payment_order_id");
        const orderRes = await placeOrder(userId, selectedAddressId, cartItems, getTotalPrice());
        const oid = orderRes?.data?.order_id;
        if (!oid) throw new Error("Order creation failed");
        sessionStorage.setItem("payment_order_id", oid);
        setOrderId(oid);

        const couponsRes = await axios.get(`${API}/coupons`, { headers: { Authorization: `Bearer ${token}` } });
        setAvailableCoupons(couponsRes.data || []);

        const res = await axios.post(
          `${API}/payments/create-intent`,
          { order_id: oid },
          { headers: { Authorization: `Bearer ${token}` } }
        );
        setClientSecret(res.data.client_secret);
      } catch (err) {
        // If order creation failed, release the lock so user can retry
        initRef.current = false;
        console.error("Payment init error:", err?.response?.status, err?.response?.data, err?.message);
        const msg = err?.response?.data?.detail || err?.message || "Failed to initialize payment. Please go back and try again.";
        setError(msg);
      } finally {
        setInitializing(false);
      }
    };

    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loading]);

  const refreshIntent = async (newAmount) => {
    setClientSecret("");
    const res = await axios.post(
      `${API}/payments/update-intent`,
      { order_id: orderId, amount: newAmount },
      { headers: { Authorization: `Bearer ${token}` } }
    );
    setClientSecret(res.data.client_secret);
  };

  const handleApplyCoupon = async (code) => {
    setCouponLoading(code);
    setCouponError("");
    try {
      const res = await axios.post(
        `${API}/coupons/apply`,
        { code, order_amount: originalTotal, order_id: orderId },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setCouponApplied(res.data);
      await refreshIntent(res.data.final_amount);
    } catch (err) {
      setCouponError(err?.response?.data?.detail || "Failed to apply coupon.");
    } finally {
      setCouponLoading(false);
    }
  };

  const handleRemoveCoupon = async () => {
    try {
      await axios.post(
        `${API}/coupons/remove`,
        { order_id: orderId },
        { headers: { Authorization: `Bearer ${token}` } }
      );
    } catch {}
    setCouponApplied(null);
    setCouponError("");
    await refreshIntent(originalTotal);
  };

  const handleSuccess = async () => {
    setSuccess(true);
    setCelebrate(true);
    sessionStorage.removeItem("payment_order_id");
    initRef.current = false; // reset for next order
    await clearCart();
    setTimeout(() => setCelebrate(false), 2800);
    setTimeout(() => navigate("/products"), 3200);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-100 to-blue-100 flex flex-col items-center py-8">

      {/* Canvas confetti */}
      <ConfettiCanvas active={celebrate} />

      {/* Centered success message */}
      {success && (
        <div style={{
          position: "fixed", inset: 0, display: "flex",
          alignItems: "center", justifyContent: "center",
          zIndex: 9999, pointerEvents: "none",
        }}>
          <div style={{
            background: "linear-gradient(135deg,#16a34a,#059669)",
            color: "#fff", borderRadius: 24, padding: "36px 56px",
            textAlign: "center", boxShadow: "0 20px 60px rgba(0,0,0,0.3)",
            animation: "popIn 0.35s cubic-bezier(0.34,1.56,0.64,1) forwards, fadeOut 0.8s 2.2s ease-in forwards",
          }}>
            <div style={{ fontSize: 56, marginBottom: 10 }}>🎊</div>
            <div style={{ fontSize: 26, fontWeight: 800, marginBottom: 6 }}>Payment Successful!</div>
            <div style={{ fontSize: 15, opacity: 0.9 }}>Thank you for your order. Redirecting to products...</div>
            <style>{`
              @keyframes popIn { from { transform: scale(0.5); opacity: 0; } to { transform: scale(1); opacity: 1; } }
              @keyframes fadeOut { from { opacity: 1; transform: scale(1); } to { opacity: 0; transform: scale(0.85); } }
            `}</style>
          </div>
        </div>
      )}
      {/* Go to Products button - top left */}
      <div className="fixed top-4 left-4 z-50">
        <button
          onClick={() => { sessionStorage.removeItem("payment_order_id"); window.location.href = "/products"; }}
          className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-indigo-500 to-purple-600 text-white text-sm font-semibold rounded-xl shadow-lg hover:from-indigo-600 hover:to-purple-700 transition-all duration-200"
        >
          ← Go to Products
        </button>
      </div>
      <div className="w-full max-w-2xl bg-white rounded-2xl shadow-lg p-6">
        <h2 className="text-2xl font-bold mb-6 text-center text-blue-700">Review & Payment</h2>

        {/* Cart items */}
        <div className="mb-4 space-y-3">
          {cartItems.map((item) => (
            <div
              key={item.cart_item_id || item.variant_id}
              className="flex items-center justify-between bg-gray-50 border border-blue-100 rounded-xl p-3 shadow-sm"
            >
              <div className="flex-1">
                <OrderProductDescription variantId={item.variant_id} />
                <div className="text-sm text-gray-600 mt-1">
                  Qty: <span className="font-semibold">{item.quantity}</span>
                  {" · "}₹{item.variant?.price}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Coupon section */}
        {!success && availableCoupons.filter(c => !c.already_used).length > 0 && (
          <div className="mb-4 rounded-xl border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-indigo-50 to-purple-50 border-b border-gray-200">
              <div className="flex items-center gap-2">
                <span className="text-lg">🎟️</span>
                <span className="font-semibold text-gray-800 text-sm">Coupons & Offers</span>
                <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium">{availableCoupons.filter(c => !c.already_used).length} available</span>
              </div>
              {couponApplied && (
                <span className="text-xs text-green-600 font-semibold">✅ {couponApplied.code} applied</span>
              )}
            </div>

            {/* Scrollable list */}
            <div className="overflow-y-auto" style={{ maxHeight: 220 }}>
              {availableCoupons.filter(c => !c.already_used).map((c) => {
                const isApplied = couponApplied?.coupon_id === c.coupon_id;
                const eligible = originalTotal >= c.min_order_amount;
                return (
                  <div
                    key={c.coupon_id}
                    className={`flex items-center gap-3 px-4 py-3 border-b border-gray-100 last:border-0 transition-colors ${
                      isApplied ? "bg-green-50" : eligible ? "bg-white hover:bg-gray-50" : "bg-gray-50"
                    }`}
                  >
                    <div className={`flex-shrink-0 px-3 py-2 rounded-lg border-2 border-dashed text-center min-w-[80px] ${
                      isApplied ? "border-green-400 bg-green-100" : eligible ? "border-indigo-300 bg-indigo-50" : "border-gray-300 bg-gray-100"
                    }`}>
                      <div className={`text-xs font-black tracking-wide ${
                        isApplied ? "text-green-700" : eligible ? "text-indigo-700" : "text-gray-400"
                      }`}>{c.code}</div>
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-semibold text-gray-800">
                        {c.discount_type === "percentage" ? `${c.discount_value}% off` : `₹${c.discount_value} off`}
                        {c.max_discount_amount ? <span className="text-xs text-gray-500 font-normal ml-1">(max ₹{c.max_discount_amount})</span> : ""}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        Min order ₹{c.min_order_amount}
                        {c.valid_until ? ` · Expires ${new Date(c.valid_until).toLocaleDateString()}` : ""}
                      </div>
                      {!eligible && (
                        <div className="text-xs text-orange-500 mt-0.5">₹{(c.min_order_amount - originalTotal).toFixed(0)} more needed</div>
                      )}
                    </div>
                    {isApplied ? (
                      <button onClick={handleRemoveCoupon} className="flex-shrink-0 text-xs px-3 py-1.5 border border-red-300 text-red-500 rounded-lg font-semibold hover:bg-red-50 transition-colors">Remove</button>
                    ) : eligible ? (
                      <button onClick={() => handleApplyCoupon(c.code)} disabled={!!couponApplied || couponLoading === c.code} className="flex-shrink-0 text-xs px-3 py-1.5 bg-indigo-600 text-white rounded-lg font-semibold hover:bg-indigo-700 disabled:opacity-40 transition-colors">
                        {couponLoading === c.code ? "..." : "Apply"}
                      </button>
                    ) : (
                      <span className="flex-shrink-0 text-xs px-3 py-1.5 bg-gray-200 text-gray-400 rounded-lg font-semibold cursor-not-allowed">Apply</span>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Footer messages */}
            {(couponError || couponApplied) && (
              <div className="px-4 py-2 bg-gray-50 border-t border-gray-100">
                {couponError && <p className="text-red-500 text-xs">{couponError}</p>}
                {couponApplied && (
                  <p className="text-green-600 text-xs font-semibold">
                    🎉 You save ₹{couponApplied.discount_amount.toFixed(2)} with {couponApplied.code}!
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        {/* Order total */}
        <div className="mb-4 border-t pt-4">
          {couponApplied && (
            <div className="flex justify-between text-sm text-gray-500 mb-1">
              <span>Original Total:</span>
              <span className="line-through">₹{originalTotal.toFixed(2)}</span>
            </div>
          )}
          {couponApplied && (
            <div className="flex justify-between text-sm text-green-600 mb-1">
              <span>Discount:</span>
              <span>- ₹{couponApplied.discount_amount.toFixed(2)}</span>
            </div>
          )}
          <div className="flex items-center justify-between">
            <span className="font-semibold text-lg">Order Total:</span>
            <span className="text-2xl font-bold text-green-700">₹{finalAmount.toFixed(2)}</span>
          </div>
        </div>

        {error && !clientSecret && <div className="text-red-600 mt-2 text-center">{error}</div>}

        {!success && initializing && (
          <div className="text-center text-gray-500 py-6">Initializing payment...</div>
        )}

        {!success && !initializing && clientSecret && (
          <Elements
            key={clientSecret}
            stripe={stripePromise}
            options={{ clientSecret, appearance: { theme: "stripe" } }}
          >
            {error && <div className="text-red-600 mb-3 text-center text-sm">{error}</div>}
            <CheckoutForm
              orderId={orderId}
              finalAmount={finalAmount}
              onSuccess={handleSuccess}
              onError={setError}
            />
          </Elements>
        )}
      </div>
    </div>
  );
};

export default Payment;
