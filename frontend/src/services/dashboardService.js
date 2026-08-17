import api from '../utils/api';

export const getMarketOverview = async () => {
  const res = await api.get('/dashboard/overview');
  return res.data;
};

export const getVixAnalytics = async () => {
  const res = await api.get('/dashboard/vix');
  return res.data;
};

export const getNotifications = async () => {
  const res = await api.get('/dashboard/notifications');
  return res.data;
};
