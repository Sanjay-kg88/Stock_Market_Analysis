import api from '../utils/api';

export const sendChatMessage = async (message) => {
  const res = await api.post('/ai-assistant/chat', { message });
  return res.data;
};
