import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

if (!process.env.REACT_APP_API_BASE_URL) {
  console.warn(
    "REACT_APP_API_BASE_URL is NOT defined, falling back to http://localhost:8000"
  );
}

export const registerUser = async (payload) => {
  const response = await axios.post(
    `${API_BASE_URL}/register`,
    payload
  );
  return response.data;
};

export const loginUser = async (payload) => {
  const response = await axios.post(
    `${API_BASE_URL}/login`,
    payload
  );
  return response.data;
};

console.log("API BASE URL =", process.env.REACT_APP_API_BASE_URL);