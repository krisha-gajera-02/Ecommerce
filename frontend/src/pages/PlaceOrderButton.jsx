import React, { useState } from "react";
import { useCart } from "../context/CartContext";
import { useNavigate } from "react-router-dom";

const PlaceOrderButton = ({ addresses }) => {
  const { cartItems } = useCart();
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const userId = localStorage.getItem("user_id");

  const handlePlaceOrder = () => {
    setError("");
    const selectedAddressId = localStorage.getItem("selected_address_id");
    if (!selectedAddressId) { setError("Please select an address."); return; }
    // Validate the stored address_id actually exists in the current user's addresses
    const valid = addresses.some((a) => a.address_id === selectedAddressId);
    if (!valid) { setError("Selected address is invalid. Please select again."); return; }
    if (!userId) { setError("User not logged in."); return; }
    if (cartItems.length === 0) { setError("Cart is empty."); return; }
    navigate("/payment");
  };

  return (
    <div>
      {error && <div className="text-red-600 mb-2">{error}</div>}
      <button
        className="px-6 py-2 bg-green-600 text-white rounded-lg font-semibold shadow hover:bg-green-700 transition-all duration-200"
        onClick={handlePlaceOrder}
        disabled={addresses.length === 0}
      >
        Place Order
      </button>
    </div>
  );
};

export default PlaceOrderButton;