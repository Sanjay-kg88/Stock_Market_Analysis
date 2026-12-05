import api from '../utils/api';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

export const getMarketConnection = async () => {
  const res = await api.get('/market/connection');
  return res.data;
};

export const getMarketStatus = async () => {
  const res = await api.get('/market/status');
  return res.data;
};

export const reloadMarketConfig = async () => {
  const res = await api.post('/market/reload-config');
  return res.data;
};

export const getMarketIndices = async () => {
  const res = await api.get('/market/indices');
  return res.data;
};

export const getBatchQuotes = async (symbols) => {
  const res = await api.post('/market/quotes', { symbols });
  return res.data;
};

export const subscribeInstruments = async (symbols, mode = 'full') => {
  const res = await api.post('/market/subscribe', { symbols, mode });
  return res.data;
};

export const getFuturesContracts = async (underlying = '', limit = 20) => {
  const params = { limit };
  if (underlying) params.underlying = underlying;
  const res = await api.get('/market/futures', { params });
  return res.data;
};

export const getOptionExpiries = async (underlying = 'NIFTY') => {
  const res = await api.get('/market/expiries', { params: { underlying } });
  return res.data;
};

export const getOptionChain = async (underlying = 'NIFTY', expiry = '', window = 12) => {
  const params = { underlying, window };
  if (expiry) params.expiry = expiry;
  const res = await api.get('/market/option-chain', { params });
  return res.data;
};

export const getMarketStreamUrl = () => `${API_BASE}/market/stream`;
