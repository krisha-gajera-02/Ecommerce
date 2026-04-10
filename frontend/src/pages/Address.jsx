import { useEffect, useState } from "react";
import Header from "../components/layout/Header";
import PlaceOrderButton from "./PlaceOrderButton";
import {
  getAddresses,
  addAddress,
  updateAddress,
  deleteAddress,
  setPrimaryAddress
} from "../api/address.api";

const Address = () => {
  const [addresses, setAddresses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [selectedAddressId, setSelectedAddressId] = useState(
    localStorage.getItem("selected_address_id") || null
  );
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({
    street_address: "",
    city: "",
    state: "",
    pin_code: "",
    landmark: "",
    is_primary: false
  });

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // ✅ ADDED (field-level errors)
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    fetchAddresses();
  }, []);

  const fetchAddresses = async () => {
    try {
      setLoading(true);
      setError("");
      const res = await getAddresses();
      setAddresses(res || []);
    } catch (err) {
      setError("Failed to fetch addresses");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    setError("");
    setSuccess("");
    try {
      await deleteAddress(id);
      setSuccess("Address deleted successfully.");
      fetchAddresses();
    } catch (err) {
      setError("Failed to delete address.");
    }
  };

  const handleEdit = (address) => {
    setForm({
      street_address: address.street_address,
      city: address.city,
      state: address.state,
      pin_code: address.pin_code,
      landmark: address.landmark || "",
      is_primary: address.is_primary || false
    });
    setEditingId(address.address_id);
    setFieldErrors({}); // ✅ ADDED
    setShowForm(true);
  };

  const handleFormChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm({
      ...form,
      [name]: type === "checkbox" ? checked : value
    });

    // ✅ ADDED
    setFieldErrors((prev) => ({ ...prev, [name]: "" }));
    setError("");
  };

  // ✅ ADDED (validation)
  const validateForm = () => {
    const errors = {};

    if (!form.street_address.trim())
      errors.street_address = "Street address is required.";

    if (!form.city.trim())
      errors.city = "City is required.";
    else if (!/^[a-zA-Z\s]+$/.test(form.city))
      errors.city = "City must contain only letters.";

    if (!form.state.trim())
      errors.state = "State is required.";
    else if (!/^[a-zA-Z\s]+$/.test(form.state))
      errors.state = "State must contain only letters.";

    if (!form.pin_code.trim())
      errors.pin_code = "PIN code is required.";
    else if (!/^\d{6}$/.test(form.pin_code))
      errors.pin_code = "PIN code must be exactly 6 digits.";

    if (form.landmark && form.landmark.length < 3)
      errors.landmark = "Landmark must be at least 3 characters.";

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setSuccess("");

    // ✅ ADDED
    if (!validateForm()) {
      setSubmitting(false);
      return;
    }

    const payload = {
      ...form,
      pin_code: String(form.pin_code),
      landmark: form.landmark.trim() || null
    };

    try {
      if (editingId) {
        await updateAddress(editingId, payload);
        setSuccess("Address updated successfully.");
      } else {
        const res = await addAddress(payload);
        const newId = res.address_id;
        if (newId) {
          setSelectedAddressId(newId);
          localStorage.setItem("selected_address_id", newId);
        }
        setSuccess("Address added successfully.");
      }
      setShowForm(false);
      setEditingId(null);
      setForm({
        street_address: "",
        city: "",
        state: "",
        pin_code: "",
        landmark: "",
        is_primary: false
      });
      setFieldErrors({});
      fetchAddresses();
    } catch (err) {
      let msg = "Failed to submit address. Please check your input.";
      if (err.response && err.response.data && err.response.data.detail) {
        if (Array.isArray(err.response.data.detail)) {
          msg = err.response.data.detail.map(d => d.msg).join("; ");
        } else if (typeof err.response.data.detail === "string") {
          msg = err.response.data.detail;
        }
      }
      setError(msg);
      console.error("Address add error:", err.response?.data || err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-200 via-purple-200 to-pink-200">
      <Header />

      <div className="max-w-xl mx-auto p-6">
        <h2 className="text-2xl font-bold mb-4">Select Address</h2>

        {error && <div className="text-red-600 mb-2">{error}</div>}
        {success && <div className="text-green-600 mb-2">{success}</div>}

        {loading ? (
          <div>Loading...</div>
        ) : addresses.length === 0 ? (
          <div>
            No address found.{" "}
            <button
              onClick={() => setShowForm(true)}
              className="text-blue-600 underline"
            >
              Add Address
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            {addresses.map((addr) => (
              <div
                key={addr.address_id}
                className={`relative border p-12 rounded-3xl shadow-2xl transition-all duration-200 bg-white flex items-center gap-10 ${
                  addr.is_primary
                    ? "border-4 border-green-500 ring-2 ring-green-200"
                    : "border-gray-200"
                }`}
                style={{ minHeight: 180, minWidth: 520, maxWidth: 700 }}
              >
                <input
                  type="radio"
                  name="selectedAddress"
                  checked={selectedAddressId === addr.address_id}
                  onChange={() => {
                    setSelectedAddressId(addr.address_id);
                    localStorage.setItem("selected_address_id", addr.address_id);
                  }}
                  className="accent-blue-600 w-6 h-6 mr-4"
                />

                <div className="flex-1">
                  <div className="font-semibold text-xl flex items-center gap-2">
                    {addr.street_address}, {addr.city}, {addr.state} {addr.pin_code}
                    {addr.is_primary && (
                      <span className="ml-2 px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full font-bold border border-green-400">Primary</span>
                    )}
                  </div>
                  {addr.landmark && (
                    <div className="text-gray-500 text-sm mt-1">Landmark: {addr.landmark}</div>
                  )}
                  <div className="flex items-center gap-2 mt-2">
                    <span className="text-sm text-gray-600">Set as Primary:</span>
                    <label className="inline-flex relative items-center cursor-pointer">
                      <input
                        type="checkbox"
                        checked={addr.is_primary}
                        onChange={async () => {
                          if (!addr.is_primary) {
                            setSubmitting(true);
                            setError("");
                            setSuccess("");
                            try {
                              await setPrimaryAddress(addr.address_id);
                              // Update locally to avoid reorder flicker
                              setAddresses((prev) =>
                                prev.map((a) => ({
                                  ...a,
                                  is_primary: a.address_id === addr.address_id,
                                }))
                              );
                              setSuccess("Primary address updated.");
                            } catch {
                              setError("Failed to set primary address.");
                            } finally {
                              setSubmitting(false);
                            }
                          }
                        }}
                        className="sr-only peer"
                        disabled={submitting || addr.is_primary}
                      />
                      <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-green-400 rounded-full peer peer-checked:bg-green-500 transition-all duration-200"></div>
                      <div className="absolute left-1 top-1 bg-white w-4 h-4 rounded-full shadow peer-checked:translate-x-full transition-transform duration-200"></div>
                    </label>
                  </div>
                </div>

                <div className="flex flex-col gap-2 ml-4">
                  <button
                    onClick={() => handleEdit(addr)}
                    className="px-3 py-1 bg-yellow-500 text-white rounded"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDelete(addr.address_id)}
                    className="px-3 py-1 bg-red-500 text-white rounded"
                    disabled={submitting}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
            <button
              onClick={() => setShowForm(true)}
              className="mt-4 px-4 py-2 bg-gradient-to-r from-green-500 to-blue-600 text-white rounded-lg font-semibold"
            >
              Add New Address
            </button>
          </div>
        )}

        {showForm && (
          <form
            onSubmit={handleFormSubmit}
            className="mt-6 space-y-3 bg-white p-4 rounded shadow"
          >
            {["street_address", "city", "state", "pin_code", "landmark"].map(
              (name) => (
                <div key={name}>
                  <input
                    name={name}
                    value={form[name]}
                    onChange={handleFormChange}
                    placeholder={name === "landmark" ? "Landmark (optional)" : name.replace("_", " ")}
                    className="w-full border p-2 rounded"
                    disabled={submitting}
                  />
                  {fieldErrors[name] && (
                    <p className="text-red-600 text-sm">
                      {fieldErrors[name]}
                    </p>
                  )}
                </div>
              )
            )}

            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                name="is_primary"
                checked={form.is_primary}
                onChange={handleFormChange}
                disabled={submitting}
              />
              Set as primary address
            </label>

            <div className="flex gap-2">
              <button
                type="submit"
                className="px-4 py-2 bg-blue-600 text-white rounded"
                disabled={submitting}
              >
                {submitting
                  ? editingId
                    ? "Updating..."
                    : "Adding..."
                  : editingId
                  ? "Update"
                  : "Add"}{" "}
                Address
              </button>

              <button
                type="button"
                onClick={() => {
                  setShowForm(false);
                  setEditingId(null);
                  setForm({
                    street_address: "",
                    city: "",
                    state: "",
                    pin_code: "",
                    landmark: "",
                    is_primary: false
                  });
                  setFieldErrors({});
                }}
                className="px-4 py-2 bg-gray-400 text-white rounded"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        <div className="flex justify-end mt-8">
          <PlaceOrderButton addresses={addresses} />
        </div>
      </div>
    </div>
  );
};

export default Address;