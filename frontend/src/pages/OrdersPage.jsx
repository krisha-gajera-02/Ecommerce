import React, { useEffect, useState } from "react";
import { cancelOrderItem } from "../api/order_item.api";
import Header from "../components/layout/Header";
import OrderProductDescription from "./OrderSummary.jsx";
import API_BASE_URL from "../api/config";

const OrdersPage = () => {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [confirmId, setConfirmId] = useState(null);

  useEffect(() => {
    const fetchOrders = async () => {
      setLoading(true);
      setError("");
      try {
        const userId = localStorage.getItem("user_id");
        const token = localStorage.getItem("access_token");
        const res = await fetch(
          `${API_BASE_URL}/view_order/${userId}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        if (!res.ok) throw new Error("Failed to fetch orders");
        const data = await res.json();
        // Sort latest order first
        data.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
        setOrders(data);
      } catch (err) {
        setError("Failed to fetch orders");
      } finally {
        setLoading(false);
      }
    };
    fetchOrders();
  }, []);

  const handleCancel = async (orderItemId) => {
    try {
      await cancelOrderItem(orderItemId);
      setOrders((prev) =>
        prev.map((order) => ({
          ...order,
          order_items: order.order_items.map((item) =>
            item.order_item_id === orderItemId ? { ...item, is_deleted: true } : item
          ),
        }))
      );
      setConfirmId(null);
    } catch {
      alert("Failed to cancel order item");
    }
  };

  return (
    <div className="min-h-screen bg-gray-100">
      <Header />
      <div className="w-full px-8 py-8">
        <h2 className="text-3xl font-bold mb-8 text-center">Your Orders</h2>
        {loading ? (
          <div className="text-center">Loading...</div>
        ) : error ? (
          <div className="text-red-600 text-center">{error}</div>
        ) : orders.length === 0 ? (
          <div className="text-center">No orders found.</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {orders.map((order) => (
              <div key={order.order_id} className="p-6 bg-white rounded-2xl shadow-lg">
                <div className="font-semibold mb-2 text-lg">Order #{order.order_id}</div>
                <div className="mb-1">Status: <span className="font-bold">{order.order_status}</span></div>
                <div className="mb-1">Total: <span className="font-bold">₹{order.total_amount}</span></div>
                {order.created_at && (
                  <div className="mb-1 text-sm text-gray-500">
                    Placed: {new Date(order.created_at).toLocaleString("en-IN")}
                  </div>
                )}
                <div className="mt-2">
                  {order.order_items && order.order_items.length > 0 ? (
                    order.order_items.map((item) => (
                      <div key={item.order_item_id} className="flex items-center gap-4 border-b py-2">
                        <div className="flex-1">
                          <OrderProductDescription variantId={item.variant_id} />
                          <div>Quantity: {item.quantity}</div>
                          <div>Price: ₹{item.price_at_purchase}</div>
                          {item.is_deleted && <span className="text-red-500 font-bold ml-2">Cancelled</span>}
                        </div>
                        {!item.is_deleted && (
                          confirmId === item.order_item_id ? (
                            <>
                              <span>Are you sure?</span>
                              <button className="ml-2 px-2 py-1 bg-red-500 text-white rounded" onClick={() => handleCancel(item.order_item_id)}>Yes</button>
                              <button className="ml-2 px-2 py-1 bg-gray-300 rounded" onClick={() => setConfirmId(null)}>No</button>
                            </>
                          ) : (
                            <button className="px-3 py-1 bg-red-500 text-white rounded" onClick={() => setConfirmId(item.order_item_id)}>Cancel</button>
                          )
                        )}
                      </div>
                    ))
                  ) : (
                    <div>No products in this order.</div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default OrdersPage;

