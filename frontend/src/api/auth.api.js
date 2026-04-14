import axios from "axios";

import API_BASE_URL from "./config";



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


