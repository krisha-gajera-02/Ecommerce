import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/layout/Header";
import ProductCard from "../components/product/ProductCard";
import { fetchProducts } from "../api/product.api";
import { useCart } from "../context/CartContext";
import axios from "axios";

const API = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const Products = () => {
  const navigate = useNavigate();
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sortBy, setSortBy] = useState("default");
  const [showAllProducts, setShowAllProducts] = useState(false);

  const [showFilters, setShowFilters] = useState(false);
  const [selectedColors, setSelectedColors] = useState([]);
  const [selectedSizes, setSelectedSizes] = useState([]);
  const [availableColors, setAvailableColors] = useState([]);
  const [availableSizes, setAvailableSizes] = useState([]);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState("");
  const [imagePreview, setImagePreview] = useState(null);
  const fileInputRef = useRef(null);

  const { getTotalItems } = useCart();

  const handleTextSearch = async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) { setSearchResults(null); return; }
    setSearchLoading(true); setSearchError("");
    try {
      const token = localStorage.getItem("access_token");
      const res = await axios.get(`${API}/search/text`, {
        params: { q: searchQuery },
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.data.message) {
        setSearchError(res.data.message);
        setSearchResults([]);
      } else {
        setSearchResults(res.data.results);
        setSearchError("");
      }
    } catch { setSearchError("Search failed. Please try again."); }
    finally { setSearchLoading(false); }
  };

  const handleImageSearch = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setImagePreview(URL.createObjectURL(file));
    setSearchLoading(true); setSearchError(""); setSearchQuery("");
    try {
      const token = localStorage.getItem("access_token");
      const formData = new FormData();
      formData.append("file", file);
      const res = await axios.post(`${API}/search/image`, formData, {
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "multipart/form-data" },
      });
      if (res.data.message) {
        setSearchError(res.data.message);
        setSearchResults([]);
      } else {
        setSearchResults(res.data.results);
        setSearchError("");
      }
    } catch { setSearchError("Image search failed. Please try again."); }
    finally { setSearchLoading(false); }
  };

  const clearSearch = () => {
    setSearchResults(null); setSearchQuery("");
    setSearchError(""); setImagePreview(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  useEffect(() => {
    const loadProducts = async () => {
      setError("");
      setLoading(true);
      try {
        const data = await fetchProducts();
        setProducts(data.products || []);
      } catch (err) {
        const status = err?.response?.status;
        if (status === 401) {
          // Token expired or invalid, redirect to login
          navigate("/login");
          return;
        }
        setError(
          err?.response?.data?.message || err?.message || "Failed to load products."
        );
      } finally {
        setLoading(false);
      }
    };

    loadProducts();
  }, [navigate]);

  // Derive available filter options from products
  useEffect(() => {
    const colorSet = new Set();
    const sizeSet = new Set();

    products.forEach((product) => {
      (product.variants || []).forEach((variant) => {
        if (variant.color) colorSet.add(variant.color);
        if (variant.size) sizeSet.add(variant.size);
      });
    });

    setAvailableColors(Array.from(colorSet).sort());
    setAvailableSizes(Array.from(sizeSet).sort());
  }, [products]);

  const sortedProducts = (() => {
    const sorted = [...products];

    switch (sortBy) {
      case "price-low-high":
        return sorted.sort((a, b) => {
          const aPrice = parseFloat(a.variants[0]?.price || 0);
          const bPrice = parseFloat(b.variants[0]?.price || 0);
          return aPrice - bPrice;
        });
      case "price-high-low":
        return sorted.sort((a, b) => {
          const aPrice = parseFloat(a.variants[0]?.price || 0);
          const bPrice = parseFloat(b.variants[0]?.price || 0);
          return bPrice - aPrice;
        });
      default:
        return sorted;
    }
  })();

  const filteredProducts = sortedProducts.filter((product) => {
    if (selectedColors.length === 0 && selectedSizes.length === 0) {
      return true;
    }

    return (product.variants || []).some((variant) => {
      const colourMatch =
        selectedColors.length === 0 || selectedColors.includes(variant.color);
      const sizeMatch =
        selectedSizes.length === 0 || selectedSizes.includes(variant.size);
      return colourMatch && sizeMatch;
    });
  });

  // Reset showAllProducts when filters change
  useEffect(() => {
    setShowAllProducts(false);
  }, [selectedColors, selectedSizes, sortBy]);

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-200 via-purple-200 to-pink-200">
      <Header />

      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Header Section */}
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-bold text-gray-800 mb-4">
            Our Products
          </h1>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Discover our amazing collection of products. Choose your favorites and add them to your cart!
          </p>
          {getTotalItems() > 0 && (
            <div className="mt-4 inline-flex items-center px-4 py-2 bg-blue-100 text-blue-800 rounded-full text-sm font-medium">
              <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4m0 0L7 13m0 0l-1.1 5H19M7 13l-1.1 5M9 21h6m-6 0a2 2 0 11-4 0 2 2 0 014 0zm6 0a2 2 0 104 0 2 2 0 01-4 0z" />
              </svg>
              {getTotalItems()} item{getTotalItems() !== 1 ? 's' : ''} in cart
            </div>
          )}
        </div>

        {/* Search Section */}
        <div className="max-w-2xl mx-auto mb-8">
          <form onSubmit={handleTextSearch} className="flex gap-2 mb-3">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by name, color, type..."
              className="flex-1 px-4 py-2 border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-400"
            />
            <button type="submit" className="px-5 py-2 bg-indigo-600 text-white rounded-xl font-semibold hover:bg-indigo-700 transition">
              Search
            </button>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              title="Search by image"
              className="px-4 py-2 bg-purple-600 text-white rounded-xl font-semibold hover:bg-purple-700 transition flex items-center gap-1"
            >
              📷
            </button>
            <input ref={fileInputRef} type="file" accept="image/*" className="hidden" onChange={handleImageSearch} />
            {searchResults !== null && (
              <button type="button" onClick={clearSearch} className="px-4 py-2 bg-gray-200 text-gray-700 rounded-xl hover:bg-gray-300 transition">✕</button>
            )}
          </form>
          {imagePreview && (
            <div className="flex items-center gap-3 mb-2">
              <img src={imagePreview} alt="query" className="w-14 h-14 object-cover rounded-lg border" />
              <span className="text-sm text-gray-500">Searching by uploaded image...</span>
            </div>
          )}
          {searchError && <p className="text-red-500 text-sm">{searchError}</p>}
        </div>

        {/* Search Results */}
        {searchLoading && (
          <div className="flex justify-center py-10">
            <div className="w-10 h-10 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin"></div>
          </div>
        )}

        {!searchLoading && searchResults !== null && (
          <div className="mb-12">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-gray-800">Search Results ({searchResults.length})</h2>
              <button onClick={clearSearch} className="text-sm text-indigo-600 hover:underline">Clear results</button>
            </div>
            {searchResults.length === 0 ? (
              <p className="text-center text-gray-500 py-8">No matching products found.</p>
            ) : (
              <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-3 2xl:grid-cols-4">
                {searchResults.map((product) => (
                  <ProductCard key={product.product_id} product={product} />
                ))}
              </div>
            )}
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div className="flex flex-col items-center justify-center py-16">
            <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mb-4"></div>
            <p className="text-gray-600 text-lg">Loading amazing products...</p>
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="max-w-md mx-auto">
            <div className="rounded-xl bg-red-50 border border-red-200 p-6 text-center">
              <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <svg className="w-6 h-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-red-800 mb-2">Oops! Something went wrong</h3>
              <p className="text-red-700">{error}</p>
            </div>
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && products.length === 0 && (
          <div className="text-center py-16">
            <div className="w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-6">
              <svg className="w-12 h-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
              </svg>
            </div>
            <h3 className="text-xl font-semibold text-gray-800 mb-2">No products available</h3>
            <p className="text-gray-600">Check back later for new arrivals!</p>
          </div>
        )}

        {/* Products Grid */}
        {!loading && !error && products.length > 0 && (
          <>
            {/* Sort + Filter Controls */}
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
              <div className="flex items-center gap-3">
                {/* Filter button */}
                <button
                  onClick={() => setShowFilters((prev) => !prev)}
                  className="bg-white border border-gray-300 rounded-lg px-4 py-2 text-gray-700 font-medium hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 focus:border-transparent flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" />
                  </svg>
                  Filter
                  {(selectedColors.length > 0 || selectedSizes.length > 0) && (
                    <span className="bg-blue-500 text-white text-xs rounded-full px-2 py-1">
                      {selectedColors.length + selectedSizes.length}
                    </span>
                  )}
                </button>

                {/* Sort dropdown */}
                <div className="relative">
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="appearance-none bg-white border border-gray-300 rounded-lg px-4 py-2 pr-8 text-gray-700 font-medium focus:ring-2 focus:ring-blue-500 focus:border-transparent cursor-pointer"
                  >
                    <option value="default">Sort by</option>
                    <option value="price-low-high">Price: Low to High</option>
                    <option value="price-high-low">Price: High to Low</option>
                  </select>
                  <div className="absolute inset-y-0 right-0 flex items-center px-2 pointer-events-none">
                    <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                    </svg>
                  </div>
                </div>
              </div>

              {showFilters && (
                <div className="bg-white border border-gray-200 rounded-lg shadow-sm p-4 w-full md:w-auto">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold text-gray-800">Filters</h3>
                    <button
                      onClick={() => {
                        setSelectedColors([]);
                        setSelectedSizes([]);
                      }}
                      className="text-xs text-blue-600 hover:text-blue-800"
                    >
                      Clear
                    </button>
                  </div>

                  <div className="mb-3">
                    <div className="text-xs font-medium text-gray-700 mb-2">Color</div>
                    <div className="flex flex-wrap gap-2">
                      {availableColors.map((color) => (
                        <button
                          key={color}
                          onClick={() => {
                            setSelectedColors((prev) =>
                              prev.includes(color)
                                ? prev.filter((c) => c !== color)
                                : [...prev, color]
                            );
                          }}
                          className={`px-3 py-1 rounded-full text-xs font-medium border ${
                            selectedColors.includes(color)
                              ? "bg-blue-500 text-white border-blue-500"
                              : "bg-white text-gray-700 border-gray-300 hover:border-gray-400"
                          }`}
                        >
                          {color}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="text-xs font-medium text-gray-700 mb-2">Size</div>
                    <div className="flex flex-wrap gap-2">
                      {availableSizes.map((size) => (
                        <button
                          key={size}
                          onClick={() => {
                            setSelectedSizes((prev) =>
                              prev.includes(size)
                                ? prev.filter((s) => s !== size)
                                : [...prev, size]
                            );
                          }}
                          className={`px-3 py-1 rounded-full text-xs font-medium border ${
                            selectedSizes.includes(size)
                              ? "bg-blue-500 text-white border-blue-500"
                              : "bg-white text-gray-700 border-gray-300 hover:border-gray-400"
                          }`}
                        >
                          {size}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>

            <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-3 2xl:grid-cols-4">
              {filteredProducts.slice(0, showAllProducts ? filteredProducts.length : 8).map((product) => (
                <ProductCard key={product.product_id} product={product} />
              ))}
            </div>

            {/* See More/Show Less Button */}
            {filteredProducts.length > 8 && (
              <div className="flex justify-center mt-12">
                <button
                  onClick={() => setShowAllProducts(!showAllProducts)}
                  className="bg-gradient-to-r from-blue-500 to-purple-600 text-white px-8 py-4 rounded-xl font-semibold hover:from-blue-600 hover:to-purple-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 flex items-center gap-3"
                >
                  {showAllProducts ? (
                    <>
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                      </svg>
                      Show Less
                    </>
                  ) : (
                    <>
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                      See More ({filteredProducts.length - 8} more)
                    </>
                  )}
                </button>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
};

export default Products;
