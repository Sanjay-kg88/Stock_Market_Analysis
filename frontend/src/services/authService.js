import api from '../utils/api';

export const login = async (email, password) => {
  const res = await api.post('/auth/login', { email, password });
  if (res.data.token) {
    localStorage.setItem('token', res.data.token);
    localStorage.setItem('user', JSON.stringify(res.data.user));
  }
  return res.data;
};

export const register = async (username, email, password) => {
  const res = await api.post('/auth/register', { username, email, password });
  if (res.data.token) {
    localStorage.setItem('token', res.data.token);
    localStorage.setItem('user', JSON.stringify(res.data.user));
  }
  return res.data;
};

export const getMe = async () => {
  const res = await api.get('/auth/me');
  return res.data;
};

export const updateSettings = async (settings) => {
  const res = await api.put('/auth/settings', { settings });
  return res.data;
};

export const changePassword = async (oldPassword, newPassword) => {
  const res = await api.put('/auth/change-password', { 
    old_password: oldPassword, 
    new_password: newPassword 
  });
  return res.data;
};

export const logout = () => {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
};
