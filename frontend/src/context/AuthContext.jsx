import React, { createContext, useState, useEffect, useContext } from 'react';
import * as authService from '../services/authService';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check local storage on load
    const storedToken = localStorage.getItem('token');
    const storedUser = localStorage.getItem('user');

    if (storedToken && storedUser) {
      setToken(storedToken);
      setUser(JSON.parse(storedUser));
      
      // Optionally verify with /auth/me
      authService.getMe()
        .then((res) => {
          if (res.user) {
            setUser(res.user);
            localStorage.setItem('user', JSON.stringify(res.user));
          }
        })
        .catch(() => {
          // Token expired or invalid
          logoutHelper();
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const loginHelper = async (email, password) => {
    setLoading(true);
    try {
      const data = await authService.login(email, password);
      setToken(data.token);
      setUser(data.user);
      return data.user;
    } catch (err) {
      throw err.response?.data?.error || 'Login failed. Please check credentials.';
    } finally {
      setLoading(false);
    }
  };

  const registerHelper = async (username, email, password) => {
    setLoading(true);
    try {
      const data = await authService.register(username, email, password);
      setToken(data.token);
      setUser(data.user);
      return data.user;
    } catch (err) {
      throw err.response?.data?.error || 'Registration failed.';
    } finally {
      setLoading(false);
    }
  };

  const logoutHelper = () => {
    authService.logout();
    setToken(null);
    setUser(null);
  };

  const updateUserSettings = async (newSettings) => {
    try {
      const data = await authService.updateSettings(newSettings);
      const updatedUser = { ...user, settings: data.settings };
      setUser(updatedUser);
      localStorage.setItem('user', JSON.stringify(updatedUser));
      return data;
    } catch (err) {
      throw err.response?.data?.error || 'Failed to update preferences.';
    }
  };

  const value = {
    user,
    token,
    loading,
    login: loginHelper,
    register: registerHelper,
    logout: logoutHelper,
    updateUserSettings,
    isAuthenticated: !!token,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => useContext(AuthContext);
