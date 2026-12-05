import api from '../utils/api';

export const getPrediction = async (symbol, refresh = false, horizonMinutes = null) => {
  const params = {};
  if (refresh) params.refresh = 'true';
  if (horizonMinutes) params.horizon_minutes = horizonMinutes;
  const res = await api.get(`/prediction/${encodeURIComponent(symbol)}`, { params });
  return res.data;
};

export const refreshPrediction = async (symbol, horizonMinutes = null) => {
  const res = await api.post('/ml/refresh', { symbol, horizon_minutes: horizonMinutes });
  return res.data;
};

export const trainPredictionModel = async (symbol, horizonMinutes = 15) => {
  const res = await api.post('/ml/train', { symbol, horizon_minutes: horizonMinutes });
  return res.data;
};

export const getPredictionHistory = async (symbol = null, limit = 20) => {
  const params = { limit };
  if (symbol) params.symbol = symbol;
  const res = await api.get('/ml/history', { params });
  return res.data;
};

export const getModelPerformance = async (symbol) => {
  const res = await api.get('/ml/performance', { params: { symbol } });
  return res.data;
};

export const getMlSettings = async () => {
  const res = await api.get('/ml/settings');
  return res.data;
};

export const updateMlSettings = async (settings) => {
  const res = await api.put('/ml/settings', settings);
  return res.data;
};
