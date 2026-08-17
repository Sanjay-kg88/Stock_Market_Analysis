import api from '../utils/api';

export const searchStocks = async (query) => {
  const res = await api.get(`/stocks/search?q=${encodeURIComponent(query)}`);
  return res.data;
};

export const getStockProfile = async (symbol) => {
  const res = await api.get(`/stocks/profile/${encodeURIComponent(symbol)}`);
  return res.data;
};
