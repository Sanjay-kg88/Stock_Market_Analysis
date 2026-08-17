import api from '../utils/api';

export const getWatchlist = async () => {
  const res = await api.get('/watchlist');
  return res.data;
};

export const addToWatchlist = async (symbol, payload = {}) => {
  const res = await api.post('/watchlist/add', { symbol, ...payload });
  return res.data;
};

export const updateWatchlist = async (symbol, payload) => {
  const res = await api.put(`/watchlist/update/${encodeURIComponent(symbol)}`, payload);
  return res.data;
};

export const removeFromWatchlist = async (symbol) => {
  const res = await api.delete(`/watchlist/remove/${encodeURIComponent(symbol)}`);
  return res.data;
};
