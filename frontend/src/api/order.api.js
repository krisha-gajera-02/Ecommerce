import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const getAuthHeaders = () => {
  const token = localStorage.getItem("access_token");
  return {
    "Content-Type": "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
  };
};

export const placeOrder = async (user_id, address_id, cartItems, total_amount) => {
  // Prepare payload for backend
  return axios.post(
    `${API_BASE_URL}/add_order`,
    {
      user_id,
      address_id,
      items: cartItems.map(item => ({
        variant_id: (item.variant && item.variant.variant_id) || item.variant_id,
        quantity: item.quantity,
        price_at_purchase: (item.variant && item.variant.price) || item.price_at_purchase || 0
      })),
      total_amount
    },
    { headers: getAuthHeaders() }
  );
};
