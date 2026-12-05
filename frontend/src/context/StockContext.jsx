import React, { createContext, useState, useEffect, useContext, useCallback, useRef } from 'react';
import { getStockProfile } from '../services/stockService';
import { getStockHistory } from '../services/historyService';
import { getStockIndicators } from '../services/indicatorService';
import { getPrediction } from '../services/predictionService';
import { getMarketConnection, getMarketStreamUrl, reloadMarketConfig, subscribeInstruments } from '../services/marketService';

const StockContext = createContext(null);

export const StockProvider = ({ children }) => {
  const [symbol, setSymbol] = useState('RELIANCE.NS');
  const [profile, setProfile] = useState(null);
  const [history, setHistory] = useState([]);
  const [hasVolume, setHasVolume] = useState(true);
  const [indicators, setIndicators] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [timeframe, setTimeframe] = useState('1D');

  const [connectionInfo, setConnectionInfo] = useState(null);
  const [liveQuotes, setLiveQuotes] = useState({});
  const [liveTick, setLiveTick] = useState(null);

  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState(null);

  const activeInstrumentKeyRef = useRef(null);

  const refreshConnectionStatus = useCallback(async () => {
    try {
      const conn = await getMarketConnection();
      setConnectionInfo(conn);
      return conn;
    } catch {
      return null;
    }
  }, []);

  const triggerCredentialReload = useCallback(async () => {
    const res = await reloadMarketConfig();
    await refreshConnectionStatus();
    return res;
  }, [refreshConnectionStatus]);

  // Connect to backend SSE live stream for real-time Upstox WebSocket V3 updates
  useEffect(() => {
    refreshConnectionStatus();
    let es = null;
    try {
      es = new EventSource(getMarketStreamUrl());
      es.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.event === 'status' && msg.data) {
            setConnectionInfo((prev) => ({ ...(prev || {}), ...msg.data }));
          } else if (msg.event === 'quotes' && msg.data) {
            setLiveQuotes((prev) => ({ ...prev, ...msg.data }));
            const activeKey = activeInstrumentKeyRef.current;
            if (activeKey && msg.data[activeKey]) {
              const tick = msg.data[activeKey];
              setLiveTick(tick);
              setProfile((prev) => {
                if (!prev || prev.instrument_key !== activeKey) return prev;
                const nextPrice = tick.live_price > 0 ? tick.live_price : prev.live_price;
                const prevClose = tick.previous_close > 0 ? tick.previous_close : prev.previous_close;
                const chg = prevClose > 0 ? Number((nextPrice - prevClose).toFixed(2)) : prev.price_change;
                const pct = prevClose > 0 ? Number(((chg / prevClose) * 100).toFixed(2)) : prev.price_change_percent;
                return {
                  ...prev,
                  live_price: nextPrice,
                  previous_close: prevClose,
                  price_change: chg,
                  price_change_percent: pct,
                  depth: tick.depth || prev.depth,
                  exchange_timestamp: tick.exchange_timestamp || prev.exchange_timestamp,
                  last_updated: tick.received_at || prev.last_updated,
                  data_status: 'LIVE',
                  source: 'Upstox_WS_V3',
                };
              });
            }
          }
        } catch {
          // ignore malformed SSE keepalive
        }
      };
    } catch {
      // EventSource fallback gracefully ignored
    }
    return () => {
      if (es) es.close();
    };
  }, [refreshConnectionStatus]);

  const fetchStockData = useCallback(async (stockSymbol, tfOverride = null) => {
    setLoading(true);
    setError(null);
    // Prevent stale data from previous stock appearing during transition
    setProfile(null);
    setIndicators(null);
    setPrediction(null);
    setLiveTick(null);

    const formattedSymbol = stockSymbol.trim();
    const activeTf = tfOverride || timeframe;

    try {
      const [profileRes, indicatorsRes, predictionRes, histRes] = await Promise.allSettled([
        getStockProfile(formattedSymbol),
        getStockIndicators(formattedSymbol, activeTf),
        getPrediction(formattedSymbol),
        getStockHistory(formattedSymbol, activeTf),
      ]);

      if (profileRes.status === 'fulfilled') {
        setProfile(profileRes.value);
        activeInstrumentKeyRef.current = profileRes.value?.instrument_key || null;
        subscribeInstruments([formattedSymbol], 'full').catch(() => {});
      } else {
        const errData = profileRes.reason?.response?.data;
        if (errData) setProfile(errData);
        setError(errData?.error || 'Market quote unavailable for selected symbol.');
      }

      if (indicatorsRes.status === 'fulfilled') {
        setIndicators(indicatorsRes.value);
      }
      if (predictionRes.status === 'fulfilled') {
        setPrediction(predictionRes.value);
      }
      if (histRes.status === 'fulfilled') {
        setHistory(histRes.value?.data || []);
        setHasVolume(Boolean(histRes.value?.has_volume ?? true));
      } else {
        setHistory([]);
      }
    } catch (err) {
      setError(err?.response?.data?.error || 'Failed to load stock data.');
    } finally {
      setLoading(false);
      setHistoryLoading(false);
    }
  }, [timeframe]);

  const updateHistory = useCallback(async (stockSymbol, tf) => {
    setHistoryLoading(true);
    try {
      const histData = await getStockHistory(stockSymbol, tf);
      setHistory(histData?.data || []);
      setHasVolume(Boolean(histData?.has_volume ?? true));
    } catch (err) {
      console.error('Error updating history timeframe:', err);
      setHistory([]);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStockData(symbol);
  }, [symbol]);

  const selectTimeframe = (tf) => {
    setTimeframe(tf);
    updateHistory(symbol, tf);
  };

  const selectStock = (sym) => {
    if (sym && sym.trim() !== symbol) {
      setSymbol(sym.trim());
    }
  };

  const value = {
    symbol,
    profile,
    history,
    hasVolume,
    indicators,
    prediction,
    timeframe,
    loading,
    historyLoading,
    error,
    connectionInfo,
    liveQuotes,
    liveTick,
    selectStock,
    selectTimeframe,
    refreshConnectionStatus,
    triggerCredentialReload,
    refetch: () => fetchStockData(symbol),
  };

  return <StockContext.Provider value={value}>{children}</StockContext.Provider>;
};

export const useStock = () => useContext(StockContext);
