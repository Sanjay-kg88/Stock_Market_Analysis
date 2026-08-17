import api from '../utils/api';

export const getMarketNews = async (query = 'stock market') => {
  const res = await api.get(`/news/market?q=${encodeURIComponent(query)}`);
  return res.data;
};

export const getCompanyNews = async (symbol) => {
  const res = await api.get(`/news/company/${encodeURIComponent(symbol)}`);
  return res.data;
};
