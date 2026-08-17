import api from '../utils/api';

export const getStockIndicators = async (symbol) => {
  const res = await api.get(`/indicators/${encodeURIComponent(symbol)}`);
  return res.data;
};
