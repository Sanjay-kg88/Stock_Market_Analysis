/**
 * NSE Market Data Service
 * =======================
 * Provides methods to call the VOLATIQ backend's /api/nse/* endpoints,
 * which in turn proxy data from the official NSE MCP servers.
 *
 * All methods return { connected: false } gracefully when NSE is unreachable,
 * so callers can degrade cleanly without crashing the UI.
 */

import api from '../utils/api';

/**
 * Fetch the CM market status and key index snapshots (NIFTY 50, BANK NIFTY, etc.)
 * @returns {Promise<{ connected: boolean, is_open: boolean|null, indices: Array }>}
 */
export const getNseMarketStatus = async () => {
  try {
    const response = await api.get('/nse/status');
    return response.data;
  } catch (err) {
    console.warn('[nseService] Market status unavailable:', err?.message);
    return { connected: false, is_open: null, indices: [] };
  }
};

/**
 * Fetch a real-time NSE quote for a given symbol.
 * Symbol can be yfinance format (RELIANCE.NS) or NSE format (RELIANCE).
 * @param {string} symbol
 * @returns {Promise<{ connected: boolean, ltp?: number, ... }>}
 */
export const getNseQuote = async (symbol) => {
  if (!symbol) return { connected: false };
  try {
    const response = await api.get(`/nse/quote/${encodeURIComponent(symbol)}`);
    return response.data;
  } catch (err) {
    console.warn(`[nseService] Quote unavailable for ${symbol}:`, err?.message);
    return { connected: false, symbol };
  }
};

/**
 * Fetch the NSE CM Bhavcopy (end-of-day) data.
 * @param {string|null} date - Optional date in YYYY-MM-DD format
 * @param {string|null} symbol - Optional symbol to filter results
 * @returns {Promise<{ connected: boolean, records: Array, count: number }>}
 */
export const getNseBhavcopy = async (date = null, symbol = null) => {
  try {
    const params = {};
    if (date) params.date = date;
    if (symbol) params.symbol = symbol;
    const response = await api.get('/nse/bhavcopy', { params });
    return response.data;
  } catch (err) {
    console.warn('[nseService] Bhavcopy unavailable:', err?.message);
    return { connected: false, records: [], count: 0 };
  }
};

/**
 * Diagnostic: list all tools available on both NSE MCP servers.
 * @returns {Promise<object>}
 */
export const getNseTools = async () => {
  try {
    const response = await api.get('/nse/tools');
    return response.data;
  } catch (err) {
    console.warn('[nseService] Tools diagnostic unavailable:', err?.message);
    return { cm_market_live: { connected: false, tools: [] }, bhavcopy: { connected: false, tools: [] } };
  }
};
