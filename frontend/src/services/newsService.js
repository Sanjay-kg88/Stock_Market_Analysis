import api from '../utils/api';

export const getMarketNews = async (query = 'stock market', refresh = false) => {
  const res = await api.get(`/news/market?q=${encodeURIComponent(query)}${refresh ? '&refresh=true' : ''}`);
  return res.data;
};

export const getMarketNewsDetailed = async (query = 'stock market', refresh = false) => {
  const res = await api.get(`/news/market?q=${encodeURIComponent(query)}&detailed=true${refresh ? '&refresh=true' : ''}`);
  return res.data;
};

export const getCompanyNews = async (symbol, refresh = false) => {
  const res = await api.get(`/news/company/${encodeURIComponent(symbol)}${refresh ? '?refresh=true' : ''}`);
  return res.data;
};

export const getNewsSentiment = async (symbol = null, query = 'stock market', refresh = false) => {
  const params = symbol ? { symbol } : { q: query };
  if (refresh) params.refresh = 'true';
  const res = await api.get('/news/sentiment', { params });
  return res.data;
};
