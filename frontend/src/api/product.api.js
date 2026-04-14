import axios from "axios";

import API_BASE_URL from "./config";

// Attach token automatically
const getAuthHeaders = () => {
  const token = localStorage.getItem("access_token");
  return {
    Authorization: `Bearer ${token}`,
  };
};

export const fetchProducts = async (page = 1, limit = 100) => {
  const response = await axios.get(
    `${API_BASE_URL}/products?page=${page}&limit=${limit}`,
    {
      headers: getAuthHeaders(),
    }
  );

  return response.data;
};
