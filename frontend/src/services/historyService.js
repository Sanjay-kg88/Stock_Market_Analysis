import api from '../utils/api';

export const getStockHistory = async (symbol, timeframe = '1D') => {
  const res = await api.get(`/history/${encodeURIComponent(symbol)}?timeframe=${timeframe}`);
  return res.data;
};
