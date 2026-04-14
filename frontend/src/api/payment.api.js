import axios from "axios";

import API_BASE_URL from "./config";

const getHeaders = () => ({
  Authorization: `Bearer ${localStorage.getItem("access_token")}`,
});

export const createPaymentIntent = async (orderId) => {
  const res = await axios.post(
    `${API_BASE_URL}/payments/create-intent`,
    { order_id: orderId },
    { headers: getHeaders() }
  );
  return res.data;
};

export const confirmPayment = async (paymentIntentId, orderId) => {
  const res = await axios.post(
    `${API_BASE_URL}/payments/confirm`,
    { payment_intent_id: paymentIntentId, order_id: orderId },
    { headers: getHeaders() }
  );
  return res.data;
};

