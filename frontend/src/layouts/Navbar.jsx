import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStock } from '../context/StockContext';
import { useTheme } from '../context/ThemeContext';
import { searchStocks } from '../services/stockService';
import { getNotifications } from '../services/dashboardService';
import { FiSearch, FiSun, FiMoon, FiBell, FiX } from 'react-icons/fi';
import NseStatusBadge from '../components/NseStatusBadge';

const Navbar = () => {
  const { symbol, selectStock } = useStock();
  const { isDark, toggleTheme } = useTheme();
  
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const dropdownRef = useRef(null);
  
  const [showNotifications, setShowNotifications] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [notifLoading, setNotifLoading] = useState(false);
  
  const navigate = useNavigate();

  // Search logic with simple debounce
  useEffect(() => {
    if (!query.trim()) {
      setSuggestions([]);
      return;
    }
    const delayDebounce = setTimeout(async () => {
      try {
        const results = await searchStocks(query);
        setSuggestions(results);
      } catch (err) {
        console.error('Failed to load search results', err);
      }
    }, 300);

    return () => clearTimeout(delayDebounce);
  }, [query]);

  // Click outside to close dropdown
  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const handleSelect = (selectedSymbol) => {
    selectStock(selectedSymbol);
    setQuery('');
    setSuggestions([]);
    setShowDropdown(false);
    navigate('/stocks');
  };

  const fetchNotifs = async () => {
    setNotifLoading(true);
    try {
      const list = await getNotifications();
      setNotifications(list);
    } catch (err) {
      console.error('Failed to load notifications', err);
    } finally {
      setNotifLoading(false);
    }
  };

  useEffect(() => {
    // Initial fetch
    fetchNotifs();
    // Poll every 30 seconds for background limit triggers
    const interval = setInterval(fetchNotifs, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (showNotifications) {
      fetchNotifs();
    }
  }, [showNotifications]);

  return (
    <header className="fixed top-0 right-0 z-10 flex h-16 w-[calc(100%-16rem)] items-center justify-between border-b border-brand-border bg-brand-surface px-8 text-brand-text">
      {/* Global Search Bar */}
      <div className="relative w-96" ref={dropdownRef}>
        <div className="flex items-center rounded-lg border border-brand-border bg-brand-bg px-3 py-1.5 focus-within:border-brand-primary">
          <FiSearch className="text-brand-muted text-base mr-2" />
          <input
            type="text"
            placeholder="Search NSE/BSE stocks & indices (e.g. Reliance, TCS, NIFTY 50)..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setShowDropdown(true);
            }}
            onFocus={() => setShowDropdown(true)}
            className="w-full bg-transparent text-xs text-brand-text placeholder-brand-muted outline-none border-none focus:ring-0"
          />
        </div>
        
        {/* Dropdown Suggestions */}
        {showDropdown && suggestions.length > 0 && (
          <ul className="absolute top-11 left-0 z-50 max-h-80 overflow-y-auto w-full rounded-lg border border-brand-border bg-brand-surface py-2 shadow-2xl">
            {suggestions.map((item) => (
              <li
                key={item.instrument_key || item.symbol}
                onClick={() => handleSelect(item.symbol)}
                className="flex items-center justify-between px-4 py-2 hover:bg-brand-active cursor-pointer"
              >
                <div className="min-w-0 pr-2">
                  <span className="font-bold text-xs text-brand-text">{item.trading_symbol || item.symbol}</span>
                  <span className="text-[10px] text-brand-muted ml-2 truncate">{item.name}</span>
                </div>
                <span className="text-[9px] font-semibold text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded uppercase shrink-0">
                  {item.exchange || item.sector}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Header Actions */}
      <div className="flex items-center gap-4">
        {/* NSE Market Status Badge */}
        <NseStatusBadge />

        {/* Active Stock Ticker Badge */}
        <div className="hidden items-center gap-1.5 rounded-full bg-brand-bg border border-brand-border px-3 py-1 text-xs font-semibold text-brand-primary md:flex">
          <span className="h-2 w-2 animate-pulse rounded-full bg-brand-success"></span>
          Active Ticker: {symbol}
        </div>

        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="flex h-9 w-9 items-center justify-center rounded-lg border border-brand-border hover:bg-brand-active text-brand-muted hover:text-brand-text transition-colors"
          title="Toggle Visual Theme"
        >
          {isDark ? <FiSun className="text-base" /> : <FiMoon className="text-base" />}
        </button>

        {/* Notification Icon */}
        <button 
          onClick={() => setShowNotifications(!showNotifications)}
          className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-brand-border hover:bg-brand-active text-brand-muted hover:text-brand-text transition-colors"
        >
          <FiBell className="text-base" />
          {notifications.length > 0 && (
            <span className="absolute top-1.5 right-1.5 h-1.5 w-1.5 rounded-full bg-brand-danger animate-pulse"></span>
          )}
        </button>
      </div>

      {/* Sliding Notification Center Sidebar */}
      {showNotifications && (
        <div className="fixed top-0 right-0 z-50 h-screen w-80 border-l border-brand-border bg-brand-surface text-brand-text shadow-2xl p-6 flex flex-col justify-between transition-transform duration-300">
          <div className="flex-1 overflow-y-auto">
            {/* Sidebar Header */}
            <div className="flex items-center justify-between border-b border-brand-border pb-4 mb-4">
              <div className="flex items-center gap-2">
                <FiBell className="text-brand-primary text-base" />
                <h3 className="text-sm font-bold text-white">System Alerts</h3>
              </div>
              <button 
                onClick={() => setShowNotifications(false)}
                className="text-brand-muted hover:text-white p-1 rounded hover:bg-brand-active"
              >
                <FiX className="text-base" />
              </button>
            </div>

            {/* Notification items */}
            {notifLoading ? (
              <div className="flex h-40 items-center justify-center text-brand-muted text-xs">
                <span className="animate-spin rounded-full h-4 w-4 border-2 border-brand-primary border-t-transparent mr-2"></span>
                Refreshing alerts...
              </div>
            ) : notifications.length > 0 ? (
              <div className="space-y-3">
                {notifications.map((n, idx) => {
                  let alertBorder = "border-brand-primary/20 bg-brand-bg/50";
                  if (n.severity === 'high' || n.severity === 'danger') alertBorder = "border-brand-danger/30 bg-brand-danger/5";
                  if (n.severity === 'warning') alertBorder = "border-brand-warning/30 bg-brand-warning/5";
                  if (n.severity === 'success') alertBorder = "border-brand-success/30 bg-brand-success/5";
                  
                  return (
                    <div key={idx} className={`p-3 rounded-lg border text-xs leading-normal ${alertBorder}`}>
                      <div className="flex items-center justify-between font-bold text-white mb-1">
                        <span>{n.title}</span>
                        <span className={`text-[8px] uppercase px-1 rounded ${
                          n.severity === 'high' || n.severity === 'danger' ? 'bg-brand-danger/20 text-brand-danger' :
                          n.severity === 'warning' ? 'bg-brand-warning/20 text-brand-warning' :
                          n.severity === 'success' ? 'bg-brand-success/20 text-brand-success' :
                          'bg-brand-primary/20 text-brand-primary'
                        }`}>
                          {n.severity}
                        </span>
                      </div>
                      <p className="text-[11px] text-brand-muted leading-tight">{n.message}</p>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="text-center py-12 text-xs text-brand-muted">
                No active notifications or limit triggers.
              </div>
            )}
          </div>
          
          <div className="border-t border-brand-border/40 pt-4 text-[10px] text-brand-muted text-center leading-tight">
            Trigger thresholds automatically computed via active portfolio watchlists & macro vix values.
          </div>
        </div>
      )}
    </header>
  );
};

export default Navbar;
