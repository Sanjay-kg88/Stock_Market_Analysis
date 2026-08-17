import api from '../utils/api';

export const getPrediction = async (symbol) => {
  const res = await api.get(`/prediction/${encodeURIComponent(symbol)}`);
  return res.data;
};
