import React, { useState, useEffect, useRef } from 'react';
import { FiWifi, FiWifiOff, FiRefreshCw } from 'react-icons/fi';
import { useStock } from '../context/StockContext';

const NseStatusBadge = () => {
  const { connectionInfo, refreshConnectionStatus, triggerCredentialReload, refetch } = useStock();
  const [showTooltip, setShowTooltip] = useState(false);
  const [reloading, setReloading] = useState(false);
  const tooltipRef = useRef(null);

  useEffect(() => {
    const interval = setInterval(refreshConnectionStatus, 30000);
    return () => clearInterval(interval);
  }, [refreshConnectionStatus]);

  useEffect(() => {
    const handler = (e) => {
      if (tooltipRef.current && !tooltipRef.current.contains(e.target)) {
        setShowTooltip(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const auth = connectionInfo?.auth || {};
  const ws = connectionInfo?.websocket || {};
  const status = auth.status || 'CONNECTING';
  const isAuth = Boolean(auth.authenticated);
  const wsState = ws.websocket_status || 'DISCONNECTED';

  const badgeStyle = () => {
    if (status === 'LIVE' && wsState === 'CONNECTED') {
      return { dot: 'bg-brand-success animate-ping', text: 'text-brand-success', label: 'UPSTOX LIVE' };
    }
    if (status === 'LIVE') {
      return { dot: 'bg-brand-success', text: 'text-brand-success', label: 'UPSTOX REST LIVE' };
    }
    if (status === 'MARKET_CLOSED' || status === 'MARKET CLOSED') {
      return { dot: 'bg-brand-warning', text: 'text-brand-warning', label: 'MARKET CLOSED' };
    }
    if (status === 'TOKEN_EXPIRED' || status === 'INVALID_TOKEN') {
      return { dot: 'bg-brand-danger', text: 'text-brand-danger', label: 'TOKEN EXPIRED' };
    }
    if (status === 'CREDENTIALS_MISSING') {
      return { dot: 'bg-brand-muted', text: 'text-brand-muted', label: 'UPSTOX SETUP REQ' };
    }
    if (wsState === 'RECONNECTING' || wsState === 'CONNECTING') {
      return { dot: 'bg-brand-warning animate-pulse', text: 'text-brand-warning', label: wsState };
    }
    return { dot: 'bg-brand-danger', text: 'text-brand-danger', label: status.replace(/_/g, ' ') };
  };

  const b = badgeStyle();

  const handleReload = async () => {
    setReloading(true);
    try {
      await triggerCredentialReload();
      await refetch();
    } finally {
      setReloading(false);
    }
  };

  return (
    <div className="relative hidden md:block" ref={tooltipRef}>
      <button
        onClick={() => setShowTooltip((prev) => !prev)}
        className="flex items-center gap-1.5 rounded-full border border-brand-border bg-brand-bg px-3 py-1 text-[10px] font-bold hover:border-brand-primary transition-colors"
        title="Upstox Market Data & WebSocket V3 Status"
      >
        <span className={`relative flex h-1.5 w-1.5 rounded-full ${b.dot}`} />
        {isAuth ? <FiWifi className="text-brand-primary text-xs" /> : <FiWifiOff className="text-brand-muted text-xs" />}
        <span className={b.text}>{b.label}</span>
      </button>

      {showTooltip && (
        <div className="absolute top-9 right-0 z-50 w-64 rounded-xl border border-brand-border bg-brand-surface shadow-2xl p-3.5 text-xs">
          <div className="flex items-center justify-between mb-2 border-b border-brand-border/40 pb-2">
            <span className="font-bold text-white text-[11px] uppercase tracking-wider">Upstox Live Feed</span>
            <span className="text-[9px] font-semibold text-brand-primary bg-brand-primary/10 px-1.5 py-0.5 rounded uppercase">
              V3
            </span>
          </div>

          <div className="space-y-1.5 text-[11px]">
            <div className="flex justify-between">
              <span className="text-brand-muted">Auth Status</span>
              <span className={`font-bold ${b.text}`}>{status}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">WebSocket V3</span>
              <span className="font-bold text-white">{wsState}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">Subscribed Keys</span>
              <span className="font-bold text-white">{ws.subscribed_count ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">Token Type</span>
              <span className="font-bold text-white">{auth.token_type || 'None'}</span>
            </div>
            {auth.error && (
              <p className="text-[10px] text-brand-warning bg-brand-warning/10 border border-brand-warning/20 rounded p-1.5 mt-1 leading-snug">
                {auth.error}
              </p>
            )}
          </div>

          <button
            onClick={handleReload}
            disabled={reloading}
            className="mt-3 w-full flex items-center justify-center gap-1.5 rounded-lg bg-brand-primary/15 border border-brand-primary/30 text-brand-primary hover:bg-brand-primary/25 py-1.5 text-[10px] font-bold transition-colors disabled:opacity-50"
          >
            <FiRefreshCw className={reloading ? 'animate-spin' : ''} />
            {reloading ? 'Reloading .env...' : 'Reload Credentials'}
          </button>
        </div>
      )}
    </div>
  );
};

export default NseStatusBadge;
