import axios from "axios";

const API = (process.env.REACT_APP_API_BASE_URL || "https://ecommerce-backend-qp4c.onrender.com").replace(/\/$/, "");

// Auto-logout on 401/403
axios.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 || err?.response?.status === 403) {
      const isAdminRoute = err?.config?.url?.includes("/admin/");
      if (isAdminRoute && err?.config?.url !== `${API}/admin/login`) {
        localStorage.removeItem("admin_token");
        localStorage.removeItem("admin_name");
        window.location.href = "/";
      }
    }
    return Promise.reject(err);
  }
);

const headers = () => ({
  Authorization: `Bearer ${localStorage.getItem("admin_token")}`,
  "Content-Type": "application/json",
});

export const adminLogin = (email, password) =>
  axios.post(`${API}/admin/login`, { email, password });

export const getDashboard = () =>
  axios.get(`${API}/admin/dashboard`, { headers: headers() });

// Users
export const getUsers = () =>
  axios.get(`${API}/admin/users`, { headers: headers() });
export const createUser = (data) =>
  axios.post(`${API}/admin/users`, data, { headers: headers() });
export const updateUser = (id, data) =>
  axios.put(`${API}/admin/users/${id}`, data, { headers: headers() });
export const deleteUser = (id) =>
  axios.delete(`${API}/admin/users/${id}`, { headers: headers() });

// Categories
export const getCategories = () =>
  axios.get(`${API}/admin/categories`, { headers: headers() });
export const createCategory = (name) =>
  axios.post(`${API}/admin/categories`, { name }, { headers: headers() });
export const deleteCategory = (id) =>
  axios.delete(`${API}/admin/categories/${id}`, { headers: headers() });

// Products
export const getProducts = () =>
  axios.get(`${API}/admin/products`, { headers: headers() });
export const createProduct = (data) =>
  axios.post(`${API}/admin/products`, data, { headers: headers() });
export const updateProduct = (id, data) =>
  axios.put(`${API}/admin/products/${id}`, data, { headers: headers() });
export const deleteProduct = (id) =>
  axios.delete(`${API}/admin/products/${id}`, { headers: headers() });

// Variants
export const addVariant = (product_id, data) =>
  axios.post(`${API}/admin/variants?product_id=${product_id}`, data, { headers: headers() });
export const updateVariant = (id, data) =>
  axios.put(`${API}/admin/variants/${id}`, data, { headers: headers() });
export const deleteVariant = (id) =>
  axios.delete(`${API}/admin/variants/${id}`, { headers: headers() });

// Orders
export const getOrders = () =>
  axios.get(`${API}/admin/orders`, { headers: headers() });
export const updateOrderStatus = (id, order_status) =>
  axios.put(`${API}/admin/orders/${id}`, { order_status }, { headers: headers() });
export const deleteOrder = (id) =>
  axios.delete(`${API}/admin/orders/${id}`, { headers: headers() });

// Coupons
export const getCoupons = () =>
  axios.get(`${API}/admin/coupons`, { headers: headers() });
export const createCoupon = (data) =>
  axios.post(`${API}/admin/coupons`, data, { headers: headers() });
export const updateCoupon = (id, data) =>
  axios.put(`${API}/admin/coupons/${id}`, data, { headers: headers() });
export const deleteCoupon = (id) =>
  axios.delete(`${API}/admin/coupons/${id}`, { headers: headers() });

// Payments
export const getPayments = () =>
  axios.get(`${API}/admin/payments`, { headers: headers() });
