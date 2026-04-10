// src/context/AuthContext.jsx
import { createContext, useEffect, useState } from "react";

export const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [authState, setAuthState] = useState({
    isAuthenticated: false,
    loading: true,
    userId: null,
  });

  // Run once on app load
  useEffect(() => {
    const token = localStorage.getItem("access_token");
    const userId = localStorage.getItem("user_id");
    if (token && userId) {
      setAuthState({
        isAuthenticated: true,
        loading: false,
        userId: userId, // keep as string (UUID)
      });
    } else {
      setAuthState({
        isAuthenticated: false,
        loading: false,
        userId: null,
      });
    }
  }, []);

  // Login handler
  const login = (data) => {
    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("refresh_token", data.refresh_token);
    if (data.user_id) {
      localStorage.setItem("user_id", data.user_id);
    }
    setAuthState({
      isAuthenticated: true,
      loading: false,
      userId: data.user_id || null,
    });
  };

  // Logout handler
  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user_id");
    setAuthState({
      isAuthenticated: false,
      loading: false,
      userId: null,
    });
  };

  return (
    <AuthContext.Provider
      value={{
        ...authState,
        login,
        logout,
      }}
    >
      {!authState.loading && children}
    </AuthContext.Provider>
  );
};