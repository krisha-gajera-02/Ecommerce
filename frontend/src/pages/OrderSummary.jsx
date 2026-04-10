import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { cancelOrderItem } from "../api/order_item.api";

export const OrderProductDescription = ({ variantId }) => {
  const [info, setInfo] = useState(null);

  useEffect(() => {
    const fetchVariant = async () => {
      try {
        const token = localStorage.getItem("access_token");
        const res = await axios.get(
          `${process.env.REACT_APP_API_BASE_URL || "http://localhost:8000"}/variant/${variantId}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        setInfo(res.data);
      } catch {
        setInfo(null);
      }
    };
    fetchVariant();
  }, [variantId]);

  return (
    <div className="flex items-center gap-3">
      <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-purple-100 rounded-lg flex items-center justify-center flex-shrink-0 overflow-hidden">
        {info?.image ? (
          <img src={info.image} alt={info.product_name} className="w-full h-full object-contain" onError={e => { e.target.style.display = "none"; }} />
        ) : (
          <div className="text-2xl opacity-20">📦</div>
        )}
      </div>
      <div>
        <div>{info ? `${info.product_name || "Product"} | Color: ${info.color || "-"} | Size: ${info.size || "-"}` : `Variant: ${variantId}`}</div>
      </div>
    </div>
  );
};

const OrderSummary = () => {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [confirmId, setConfirmId] = useState(null);

  const navigate = useNavigate();
  const userId = localStorage.getItem("user_id");

  useEffect(() => {
    const fetchOrders = async () => {
      setLoading(true);
      setError("");
      try {
        const token = localStorage.getItem("access_token");
        const res = await fetch(
          `${process.env.REACT_APP_API_BASE_URL || "http://localhost:8000"}/view_order/${userId}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        if (res.status === 404) { setOrders([]); return; }
        if (!res.ok) throw new Error("Failed");
        const data = await res.json();
        setOrders(data || []);
      } catch {
        setError("Failed to fetch orders");
      } finally {
        setLoading(false);
      }
    };
    fetchOrders();
  }, [userId]);

  const handleCancel = async (orderItemId, orderIdx) => {
    try {
      await cancelOrderItem(orderItemId);
      setOrders((prev) =>
        prev.map((order, idx) =>
          idx !== orderIdx ? order : {
            ...order,
            order_items: order.order_items.map((item) =>
              item.order_item_id === orderItemId ? { ...item, is_deleted: true } : item
            ),
          }
        )
      );
      setConfirmId(null);
    } catch {
      alert("Failed to cancel order item");
    }
  };

  return (
    <div className="min-h-screen bg-gray-100 p-6">
      <h2 className="text-2xl font-bold mb-4">Order Summary</h2>
      {error && <div className="text-red-600 mb-2">{error}</div>}
      {loading ? (
        <div className="text-center text-gray-500 py-10">Loading...</div>
      ) : orders.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16">
          <div className="bg-white rounded-2xl shadow-lg p-10 max-w-md w-full text-center">
            <div className="text-6xl mb-4">🛎️</div>
            <h3 className="text-xl font-bold text-gray-800 mb-2">No Orders Yet</h3>
            <p className="text-gray-500 mb-6">You haven't placed any orders yet. Start shopping and your orders will appear here.</p>
            <button onClick={() => navigate("/products")} className="px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition">Start Shopping</button>
          </div>
        </div>
      ) : (
        <div className="space-y-8">
          {orders.map((order, orderIdx) => (
            <div key={order.order_id} className="border rounded-lg shadow bg-white p-4">
              <div className="font-bold text-lg mb-2">Order Date: {order.created_at ? new Date(order.created_at).toLocaleDateString() : "-"}</div>
              <div className="mb-2">Total: ₹{order.total_amount}</div>
              <div className="mb-2">Status: {order.order_status}</div>
              <div className="space-y-2">
                {order.order_items.length === 0 ? (
                  <div className="text-gray-500">No products in this order.</div>
                ) : (
                  order.order_items.map((item) => (
                    <div key={item.order_item_id} className="flex items-center justify-between bg-gray-50 p-2 rounded">
                      <div className="flex-1">
                        <OrderProductDescription variantId={item.variant_id} />
                        <div className="mt-1">Quantity: {item.quantity}</div>
                        <div>Price: ₹{item.price_at_purchase}</div>
                        {item.is_deleted && <span className="text-red-500 font-bold">Cancelled</span>}
                      </div>
                      {!item.is_deleted && (
                        confirmId === item.order_item_id ? (
                          <>
                            <span>Are you sure?</span>
                            <button className="ml-2 px-2 py-1 bg-red-500 text-white rounded" onClick={() => handleCancel(item.order_item_id, orderIdx)}>Yes</button>
                            <button className="ml-2 px-2 py-1 bg-gray-300 rounded" onClick={() => setConfirmId(null)}>No</button>
                          </>
                        ) : (
                          <button className="px-3 py-1 bg-red-500 text-white rounded" onClick={() => setConfirmId(item.order_item_id)}>Cancel</button>
                        )
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          ))}
        </div>
      )}
      <div className="flex gap-4 mt-6">
        <button className="px-4 py-2 bg-blue-600 text-white rounded" onClick={() => navigate("/products")}>Back to Products</button>
      </div>
    </div>
  );
};

export default OrderSummary;
