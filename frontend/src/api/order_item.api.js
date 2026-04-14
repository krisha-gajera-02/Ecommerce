import axios from "axios";

import API_BASE_URL from "./config";

const getAuthHeaders = () => {
  const token = localStorage.getItem("access_token");
  return {
    "Content-Type": "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
  };
};

export const cancelOrderItem = async (order_item_id) => {
  return axios.put(
    `${API_BASE_URL}/order_item/${order_item_id}/cancel`,
    {},
    { headers: getAuthHeaders() }
  );
};

