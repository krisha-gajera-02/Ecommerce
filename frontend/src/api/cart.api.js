import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL;

const getAuthHeaders = () => {
  const token = localStorage.getItem("access_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
};

export const addToCart = async (product_id, variant_id, quantity) => {
  return axios.post(
    `${API_BASE_URL}/add_cart`,
    { product_id, variant_id, quantity },
    { headers: getAuthHeaders() }
  );
};

export const getCart = async () => {
  // Add cache-busting header
  return axios.get(`${API_BASE_URL}/cart/view`, {
    headers: {
      ...getAuthHeaders(),
      'Cache-Control': 'no-cache',
      'Pragma': 'no-cache',
      'Expires': '0',
      'X-Cache-Bust': Date.now(),
    },
  });
};

export const updateCart = async (cart_item_id, quantity) => {
  return axios.put(
    `${API_BASE_URL}/cart/item/${cart_item_id}?quantity=${quantity}`,
    {},
    { headers: getAuthHeaders() }
  );
};


export const deleteCartItem = async (cart_item_id) => {
  return axios.delete(`${API_BASE_URL}/cart/item/${cart_item_id}`, {
    headers: getAuthHeaders(),
  });
};

export const clearCartApi = async () => {
  return axios.delete(`${API_BASE_URL}/cart/clear`, {
    headers: getAuthHeaders(),
  });
};
