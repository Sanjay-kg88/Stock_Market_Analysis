import React, { createContext, useState, useEffect, useContext, useCallback } from 'react';
import { getStockProfile } from '../services/stockService';
import { getStockHistory } from '../services/historyService';
import { getStockIndicators } from '../services/indicatorService';
import { getPrediction } from '../services/predictionService';

const StockContext = createContext(null);

export const StockProvider = ({ children }) => {
  const [symbol, setSymbol] = useState('RELIANCE.NS');
  const [profile, setProfile] = useState(null);
  const [history, setHistory] = useState([]);
  const [indicators, setIndicators] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [timeframe, setTimeframe] = useState('1D');
  
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState(null);

  // Fetch full stock analytics in parallel
  const fetchStockData = useCallback(async (stockSymbol) => {
    setLoading(true);
    setError(null);
    try {
      const formattedSymbol = stockSymbol.toUpperCase().strip ? stockSymbol.toUpperCase().trim() : stockSymbol.toUpperCase();
      
      // Load Profile, Indicators, and Predictions concurrently
      const [profileData, indicatorsData, predictionData] = await Promise.all([
        getStockProfile(formattedSymbol),
        getStockIndicators(formattedSymbol),
        getPrediction(formattedSymbol)
      ]);

      setProfile(profileData);
      setIndicators(indicatorsData);
      setPrediction(predictionData);
      
      // Fetch initial history
      setHistoryLoading(true);
      const histData = await getStockHistory(formattedSymbol, timeframe);
      setHistory(histData.data || []);
    } catch (err) {
      console.error("Error loading stock information:", err);
      setError(err.response?.data?.error || 'Failed to load stock information.');
    } finally {
      setLoading(false);
      setHistoryLoading(false);
    }
  }, [timeframe]);

  // Load history separately when timeframe changes to keep UI snappy
  const updateHistory = useCallback(async (stockSymbol, tf) => {
    setHistoryLoading(true);
    try {
      const histData = await getStockHistory(stockSymbol, tf);
      setHistory(histData.data || []);
    } catch (err) {
      console.error("Error updating history timeframe:", err);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  // Sync on symbol change
  useEffect(() => {
    fetchStockData(symbol);
  }, [symbol, fetchStockData]);

  // Sync on timeframe change
  const selectTimeframe = (tf) => {
    setTimeframe(tf);
    updateHistory(symbol, tf);
  };

  const selectStock = (sym) => {
    if (sym && sym !== symbol) {
      setSymbol(sym);
    }
  };

  const value = {
    symbol,
    profile,
    history,
    indicators,
    prediction,
    timeframe,
    loading,
    historyLoading,
    error,
    selectStock,
    selectTimeframe,
    refetch: () => fetchStockData(symbol)
  };

  return <StockContext.Provider value={value}>{children}</StockContext.Provider>;
};

export const useStock = () => useContext(StockContext);
