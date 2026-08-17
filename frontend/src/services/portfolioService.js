import api from '../utils/api';

export const getPortfolioSummary = async () => {
  const res = await api.get('/portfolio/summary');
  return res.data;
};

export const buyStock = async (symbol, shares, buyPrice, purchaseDate = null) => {
  const res = await api.post('/portfolio/buy', {
    symbol,
    shares,
    buy_price: buyPrice,
    purchase_date: purchaseDate
  });
  return res.data;
};

export const sellStock = async (symbol, shares) => {
  const res = await api.post('/portfolio/sell', { symbol, shares });
  return res.data;
};

export const deleteStockTransactions = async (symbol) => {
  const res = await api.delete(`/portfolio/delete/${encodeURIComponent(symbol)}`);
  return res.data;
};
