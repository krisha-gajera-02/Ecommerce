import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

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
