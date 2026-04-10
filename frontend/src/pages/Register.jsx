import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { registerUser } from "../api/auth.api";

const fields = [
  { name: "full_name", label: "Full Name", type: "text" },
  { name: "email", label: "Email", type: "email" },
  { name: "password", label: "Password", type: "password" },
  { name: "mobile_no", label: "Mobile Number", type: "text" },
];

// Client-side validation rules matching backend validators
const validate = (form) => {
  const errors = {};

  if (!form.full_name || form.full_name.trim().length < 2)
    errors.full_name = "Full name must be at least 2 characters.";
  else if (!/^[A-Za-z ]+$/.test(form.full_name))
    errors.full_name = "Full name can only contain letters and spaces.";

  if (!form.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email))
    errors.email = "Enter a valid email address.";

  if (!form.password || form.password.length < 8)
    errors.password = "Password must be at least 8 characters.";
  else if (!/[a-z]/.test(form.password))
    errors.password = "Password must contain at least one lowercase letter.";
  else if (!/[A-Z]/.test(form.password))
    errors.password = "Password must contain at least one uppercase letter.";
  else if (!/\d/.test(form.password))
    errors.password = "Password must contain at least one digit.";
  else if (!/[^A-Za-z0-9]/.test(form.password))
    errors.password = "Password must contain at least one special character.";

  if (!form.mobile_no || !/^\d{10}$/.test(form.mobile_no))
    errors.mobile_no = "Mobile number must be exactly 10 digits.";

  return errors;
};

const Register = () => {
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", mobile_no: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [loading, setLoading] = useState(false);
  const [registered, setRegistered] = useState(null); // stores full_name after success

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    // Clear field error on change
    if (errors[e.target.name]) setErrors({ ...errors, [e.target.name]: "" });
    setServerError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError("");

    // Client-side validation first
    const validationErrors = validate(form);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setLoading(true);
    try {
      await registerUser(form);
      setRegistered(form.full_name);
    } catch (err) {
      const detail = err?.response?.data?.detail;
      if (Array.isArray(detail)) {
        // Pydantic validation errors — map field errors
        const fieldErrors = {};
        detail.forEach((d) => {
          const field = d.loc?.[1];
          if (field) fieldErrors[field] = d.msg.replace("Value error, ", "");
          else setServerError(d.msg);
        });
        setErrors(fieldErrors);
      } else if (typeof detail === "string") {
        setServerError(detail);
      } else {
        setServerError("Registration failed. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-200 via-purple-200 to-pink-200 flex items-center justify-center px-4">

      {/* Success Modal */}
      {registered && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-sm w-full mx-4 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h2 className="text-2xl font-bold text-gray-800 mb-2">Welcome, {registered}!</h2>
            <p className="text-gray-500 mb-6">
              You are successfully registered. Now please login to the website to continue shopping.
            </p>
            <button
              onClick={() => navigate("/login")}
              className="w-full px-6 py-3 bg-indigo-600 text-white rounded-lg font-semibold hover:bg-indigo-700 transition"
            >
              Login
            </button>
          </div>
        </div>
      )}
      <div className="bg-white p-8 rounded-lg shadow-lg w-full max-w-md">
        <h2 className="text-2xl font-bold mb-6 text-center">Register</h2>

        {serverError && (
          <div className="mb-4 p-3 bg-red-50 border border-red-300 text-red-600 rounded text-sm">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {fields.map(({ name, label, type }) => (
            <div key={name} className="mb-4">
              <input
                name={name}
                type={type}
                placeholder={label}
                value={form[name]}
                onChange={handleChange}
                className={`w-full p-2 border rounded focus:outline-none focus:ring-2 ${
                  errors[name]
                    ? "border-red-400 focus:ring-red-300"
                    : "border-gray-300 focus:ring-indigo-300"
                }`}
              />
              {errors[name] && (
                <p className="mt-1 text-sm text-red-500">{errors[name]}</p>
              )}
            </div>
          ))}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-indigo-600 text-white py-2 rounded hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? "Registering..." : "Register"}
          </button>

          <p className="mt-4 text-center text-sm text-gray-600">
            Already have an account?{" "}
            <span
              className="text-indigo-600 cursor-pointer hover:underline"
              onClick={() => navigate("/login")}
            >
              Login
            </span>
          </p>
        </form>
      </div>
    </div>
  );
};

export default Register;
