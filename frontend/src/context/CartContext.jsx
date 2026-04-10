import { createContext, useContext, useState, useEffect } from "react";
import { useContext as useReactContext } from "react";
import { AuthContext } from "./AuthContext";
import {
  addToCart as apiAddToCart,
  getCart as apiGetCart,
  updateCart as apiUpdateCart,
  deleteCartItem as apiDeleteCartItem,
  clearCartApi,
} from "../api/cart.api";

const CartContext = createContext();

export const useCart = () => {
  const context = useReactContext(CartContext);
  if (!context) {
    throw new Error("useCart must be used within a CartProvider");
  }
  return context;
};

export const CartProvider = ({ children }) => {
  const { userId, isAuthenticated } = useReactContext(AuthContext);
  const [cartItems, setCartItems] = useState([]);
  const [loading, setLoading] = useState(true);

  // Fetch cart from backend when user logs in
  useEffect(() => {
    if (isAuthenticated && userId) {
      setLoading(true);
      apiGetCart()
        .then((res) => {
          setCartItems(res.data.items || []);
        })
        .catch(() => setCartItems([]))
        .finally(() => setLoading(false));
    } else {
      setCartItems([]);
      setLoading(false);
    }
  }, [isAuthenticated, userId]);

  const addToCart = async (product_id, variant_id, quantity = 1) => {
    if (!userId) {
      alert("You must be logged in to add to cart.");
      return;
    }
    setLoading(true);
    try {
      await apiAddToCart(product_id, variant_id, quantity);
      const res = await apiGetCart();
      setCartItems(res.data.items || []);
    } catch (err) {
      throw err; // let ProductCard handle the error
    } finally {
      setLoading(false);
    }
  };

  const updateQuantity = async (cart_id, quantity) => {
    if (!userId) return;
    setLoading(true);
    try {
      await apiUpdateCart(cart_id, quantity);
      const res = await apiGetCart();
      setCartItems(res.data.items || []);
    } finally {
      setLoading(false);
    }
  };

  const removeFromCart = async (cart_id) => {
    if (!userId) return;
    setLoading(true);
    try {
      await apiDeleteCartItem(cart_id);
      const res = await apiGetCart();
      setCartItems(res.data.items || []);
    } finally {
      setLoading(false);
    }
  };

  const getTotalItems = () => {
    return cartItems.reduce((total, item) => total + item.quantity, 0);
  };

  const getTotalPrice = () => {
  return cartItems.reduce((total, item) => {
    const variant = item.variant;
    if (variant) {
      return total + (item.quantity * (variant.price || 0));
    }
    return total;
  }, 0);
};


  const clearCart = async () => {
    if (!userId) return;
    setLoading(true);
    try {
      await clearCartApi();
      setCartItems([]);
    } finally {
      setLoading(false);
    }
  };

  const value = {
    cartItems,
    loading,
    addToCart,
    removeFromCart,
    updateQuantity,
    getTotalItems,
    getTotalPrice,
    clearCart,
  };

  return (
    <CartContext.Provider value={value}>
      {children}
    </CartContext.Provider>
  );
};