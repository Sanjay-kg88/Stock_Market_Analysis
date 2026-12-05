import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import ProtectedRoute from './ProtectedRoute';
import Layout from '../layouts/Layout';

// Public Pages
import Login from '../pages/Login/Login';
import Register from '../pages/Register/Register';

// Protected Pages
import Dashboard from '../pages/Dashboard/Dashboard';
import Stocks from '../pages/Stocks/Stocks';
import Portfolio from '../pages/Portfolio/Portfolio';
import Watchlist from '../pages/Watchlist/Watchlist';
import Prediction from '../pages/Prediction/Prediction';
import News from '../pages/News/News';
import AIAssistant from '../pages/AIAssistant/AIAssistant';
import Profile from '../pages/Profile/Profile';
import FuturesOptions from '../pages/FnO/FuturesOptions';

const AppRoutes = () => {
  return (
    <Routes>
      {/* Public Authentication Routes */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      {/* Protected Trading Terminal Routes */}
      <Route 
        path="/" 
        element={
          <ProtectedRoute>
            <Layout>
              <Dashboard />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/stocks" 
        element={
          <ProtectedRoute>
            <Layout>
              <Stocks />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/fno" 
        element={
          <ProtectedRoute>
            <Layout>
              <FuturesOptions />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/portfolio" 
        element={
          <ProtectedRoute>
            <Layout>
              <Portfolio />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/watchlist" 
        element={
          <ProtectedRoute>
            <Layout>
              <Watchlist />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/predictions" 
        element={
          <ProtectedRoute>
            <Layout>
              <Prediction />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/news" 
        element={
          <ProtectedRoute>
            <Layout>
              <News />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/assistant" 
        element={
          <ProtectedRoute>
            <Layout>
              <AIAssistant />
            </Layout>
          </ProtectedRoute>
        } 
      />
      <Route 
        path="/profile" 
        element={
          <ProtectedRoute>
            <Layout>
              <Profile />
            </Layout>
          </ProtectedRoute>
        } 
      />

      {/* Fallback wildcard redirecting to Dashboard */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default AppRoutes;
