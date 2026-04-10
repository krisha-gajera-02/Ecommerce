import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL;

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