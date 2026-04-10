import { Link } from "react-router-dom";
import { useContext } from "react";
import { AuthContext } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";

const Header = () => {
  const { isAuthenticated, logout } = useContext(AuthContext);
  const { getTotalItems } = useCart();

  return (
    <header className="bg-white shadow-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 py-4 flex justify-between items-center">
        <Link to="/" className="text-2xl font-bold text-gray-800 hover:text-indigo-600 transition-colors">
          Ecommerce App
        </Link>

        <nav className="flex gap-6 items-center">
          <Link to="/" className="text-gray-700 hover:text-indigo-600 transition-colors">
            Home
          </Link>

          {isAuthenticated && (
            <>
              <Link to="/products" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Products
              </Link>
              <Link to="/order-summary" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Orders
              </Link>
            </>
          )}

          {/* Cart Icon */}
          {isAuthenticated && (
            <div className="relative">
              <Link to="/cart" className="text-gray-700 hover:text-indigo-600 transition-colors flex items-center">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4m0 0L7 13m0 0l-1.1 5H19M7 13l-1.1 5M9 21h6m-6 0a2 2 0 11-4 0 2 2 0 014 0zm6 0a2 2 0 104 0 2 2 0 01-4 0z" />
                </svg>
                {getTotalItems() > 0 && (
                  <span className="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center font-bold">
                    {getTotalItems()}
                  </span>
                )}
              </Link>
            </div>
          )}

          {!isAuthenticated ? (
            <>
              <Link to="/login" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Login
              </Link>
              <Link to="/register" className="text-gray-700 hover:text-indigo-600 transition-colors">
                Register
              </Link>
            </>
          ) : (
            <button
              onClick={logout}
              className="text-red-500 hover:text-red-700 transition-colors"
            >
              Logout
            </button>
          )}
        </nav>
      </div>
    </header>
  );
};

export default Header;