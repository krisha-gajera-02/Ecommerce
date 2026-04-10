

import axios from "axios";

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const getAuthHeaders = () => {
  const token = localStorage.getItem("access_token"); // must exist
  return {
    "Content-Type": "application/json",
    ...(token && { Authorization: `Bearer ${token}` }),
  };
};

// Set address as primary
export const setPrimaryAddress = async (id) => {
  const res = await axios.put(
    `${API_BASE_URL}/address/${id}/primary`,
    {},
    { headers: getAuthHeaders() }
  );
  return res.data;
};

export const getAddresses = async () => {
  const res = await axios.get(`${API_BASE_URL}/address`, {
    headers: getAuthHeaders(),
  });
  return res.data;
};

export const addAddress = async (payload) => {
  console.log("POST /address payload 👉", payload); // DEBUG (remove later)

  const res = await axios.post(
    `${API_BASE_URL}/address`,
    payload,
    {
      headers: getAuthHeaders(),
    }
  );
  return res.data;
};

export const updateAddress = async (id, payload) => {
  const res = await axios.put(
    `${API_BASE_URL}/address/${id}`,
    payload,
    {
      headers: getAuthHeaders(),
    }
  );
  return res.data;
};

export const deleteAddress = async (id) => {
  const res = await axios.delete(
    `${API_BASE_URL}/address/${id}`,
    {
      headers: getAuthHeaders(),
    }
  );
  return res.data;
};