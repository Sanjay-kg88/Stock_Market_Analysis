import React, { useState, useEffect, useCallback } from 'react';
import { getFuturesContracts, getOptionChain, getOptionExpiries } from '../../services/marketService';
import { FiLayers, FiRefreshCw, FiAlertTriangle } from 'react-icons/fi';

const FNO_UNDERLYINGS = ['NIFTY', 'BANKNIFTY', 'FINNIFTY', 'SENSEX', 'RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK', 'SBIN'];

const fmt = (v, dec = 2) => (v !== null && v !== undefined && !isNaN(v) ? Number(v).toFixed(dec) : '—');
const fmtInt = (v) => (v !== null && v !== undefined && !isNaN(v) ? Number(v).toLocaleString('en-IN') : '—');

const FuturesOptions = () => {
  const [tab, setTab] = useState('option-chain');
  const [underlying, setUnderlying] = useState('NIFTY');
  const [expiries, setExpiries] = useState([]);
  const [expiry, setExpiry] = useState('');

  const [chain, setChain] = useState(null);
  const [futures, setFutures] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const expRes = await getOptionExpiries(underlying);
      const expList = expRes?.expiries || [];
      setExpiries(expList);
      const targetExpiry = expiry && expList.includes(expiry) ? expiry : expList[0] || '';
      if (targetExpiry !== expiry) setExpiry(targetExpiry);

      const [chainRes, futRes] = await Promise.all([
        getOptionChain(underlying, targetExpiry, 12),
        getFuturesContracts(underlying, 15),
      ]);
      setChain(chainRes);
      setFutures(futRes);
    } finally {
      setLoading(false);
    }
  }, [underlying, expiry]);

  useEffect(() => {
    loadData();
  }, [underlying, expiry]);

  const summary = chain?.summary || {};
  const rows = chain?.rows || [];
  const futContracts = futures?.contracts || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between border-b border-brand-border/60 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <FiLayers className="text-brand-primary text-xl" />
            <h2 className="text-xl font-bold text-white">Futures &amp; Option Chain</h2>
          </div>
          <p className="text-xs text-brand-muted mt-1">
            Live Upstox Derivatives: Option Chain, Strike Greeks, Open Interest, PCR, Max Pain &amp; Futures Contracts
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={underlying}
            onChange={(e) => {
              setExpiry('');
              setUnderlying(e.target.value);
            }}
            className="rounded-lg border border-brand-border bg-brand-surface px-3 py-2 text-xs font-bold text-white outline-none"
          >
            {FNO_UNDERLYINGS.map((u) => (
              <option key={u} value={u}>{u}</option>
            ))}
          </select>

          {expiries.length > 0 && (
            <select
              value={expiry}
              onChange={(e) => setExpiry(e.target.value)}
              className="rounded-lg border border-brand-border bg-brand-surface px-3 py-2 text-xs font-bold text-white outline-none"
            >
              {expiries.map((ex) => (
                <option key={ex} value={ex}>{ex}</option>
              ))}
            </select>
          )}

          <button
            onClick={loadData}
            className="flex items-center gap-1.5 rounded-lg bg-brand-primary px-3.5 py-2 text-xs font-bold text-white hover:bg-brand-primary/90"
          >
            <FiRefreshCw className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Tab Switcher */}
      <div className="flex gap-2 bg-brand-bg p-1 rounded-xl border border-brand-border max-w-fit">
        <button
          onClick={() => setTab('option-chain')}
          className={`rounded-lg px-4 py-2 text-xs font-bold ${tab === 'option-chain' ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-white'}`}
        >
          Option Chain
        </button>
        <button
          onClick={() => setTab('futures')}
          className={`rounded-lg px-4 py-2 text-xs font-bold ${tab === 'futures' ? 'bg-brand-active text-white' : 'text-brand-muted hover:text-white'}`}
        >
          Futures Contracts
        </button>
      </div>

      {/* Status / Error Banner */}
      {(chain?.error || futures?.error) && (
        <div className="rounded-xl border border-brand-warning/40 bg-brand-warning/10 p-4 text-xs text-brand-warning flex items-start gap-2.5">
          <FiAlertTriangle className="text-base shrink-0 mt-0.5" />
          <div>
            <p className="font-bold text-white">Upstox F&amp;O Status: {chain?.data_status || futures?.data_status}</p>
            <p className="text-brand-muted mt-0.5">{chain?.error || futures?.error}</p>
          </div>
        </div>
      )}

      {tab === 'option-chain' && (
        <>
          {/* Summary KPIs */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] font-bold text-brand-muted uppercase">Spot Price</span>
              <p className="text-lg font-extrabold text-white mt-1">{chain?.spot_price ? `₹${chain.spot_price.toLocaleString('en-IN')}` : '—'}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] font-bold text-brand-muted uppercase">Put-Call Ratio (PCR)</span>
              <p className="text-lg font-extrabold text-brand-primary mt-1">{summary.pcr ?? '—'}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] font-bold text-brand-muted uppercase">Max Pain Strike</span>
              <p className="text-lg font-extrabold text-brand-warning mt-1">{summary.max_pain ? `₹${summary.max_pain.toLocaleString('en-IN')}` : '—'}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] font-bold text-brand-muted uppercase">Total Call OI</span>
              <p className="text-lg font-extrabold text-brand-danger mt-1">{fmtInt(summary.total_call_oi)}</p>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-surface p-4">
              <span className="text-[10px] font-bold text-brand-muted uppercase">Total Put OI</span>
              <p className="text-lg font-extrabold text-brand-success mt-1">{fmtInt(summary.total_put_oi)}</p>
            </div>
          </div>

          {/* Option Chain Table */}
          <div className="rounded-xl border border-brand-border bg-brand-surface p-4 overflow-x-auto">
            {rows.length > 0 ? (
              <table className="w-full text-[11px] text-right border-collapse">
                <thead>
                  <tr className="border-b border-brand-border text-[10px] text-brand-muted uppercase">
                    <th className="py-2 px-1.5 text-brand-danger">CE OI</th>
                    <th className="py-2 px-1.5">Chg OI</th>
                    <th className="py-2 px-1.5">Vol</th>
                    <th className="py-2 px-1.5">IV</th>
                    <th className="py-2 px-1.5">Delta</th>
                    <th className="py-2 px-1.5">Gamma</th>
                    <th className="py-2 px-1.5">Theta</th>
                    <th className="py-2 px-1.5">Vega</th>
                    <th className="py-2 px-2 text-white">CE LTP</th>
                    <th className="py-2 px-3 text-center bg-brand-bg text-brand-primary font-black">STRIKE</th>
                    <th className="py-2 px-2 text-white">PE LTP</th>
                    <th className="py-2 px-1.5">Vega</th>
                    <th className="py-2 px-1.5">Theta</th>
                    <th className="py-2 px-1.5">Gamma</th>
                    <th className="py-2 px-1.5">Delta</th>
                    <th className="py-2 px-1.5">IV</th>
                    <th className="py-2 px-1.5">Vol</th>
                    <th className="py-2 px-1.5">Chg OI</th>
                    <th className="py-2 px-1.5 text-brand-success">PE OI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-border/30">
                  {rows.map((r) => {
                    const isAtm = chain?.atm_strike === r.strike_price;
                    return (
                      <tr key={r.strike_price} className={isAtm ? 'bg-brand-primary/10' : 'hover:bg-brand-active/15'}>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.call.oi)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.call.oi_change)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.call.volume)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.call.iv, 1)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.call.delta, 3)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.call.gamma, 4)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.call.theta, 2)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.call.vega, 2)}</td>
                        <td className="py-2 px-2 font-bold text-white">{fmt(r.call.ltp)}</td>
                        <td className="py-2 px-3 text-center font-black text-brand-primary bg-brand-bg/60">
                          {r.strike_price}
                        </td>
                        <td className="py-2 px-2 font-bold text-white">{fmt(r.put.ltp)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.put.vega, 2)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.put.theta, 2)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.put.gamma, 4)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.put.delta, 3)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmt(r.put.iv, 1)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.put.volume)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.put.oi_change)}</td>
                        <td className="py-2 px-1.5 text-brand-muted">{fmtInt(r.put.oi)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            ) : (
              <div className="py-12 text-center text-xs text-brand-muted">
                No option chain data available yet. Configure Upstox credentials in <code>backend/.env</code> to load live option chain &amp; Greeks.
              </div>
            )}
          </div>
        </>
      )}

      {tab === 'futures' && (
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6 overflow-x-auto">
          {futContracts.length > 0 ? (
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-brand-border text-[10px] text-brand-muted uppercase">
                  <th className="py-2.5 px-2">Contract</th>
                  <th className="py-2.5 px-2">Expiry</th>
                  <th className="py-2.5 px-2">Lot Size</th>
                  <th className="py-2.5 px-2 text-right">LTP</th>
                  <th className="py-2.5 px-2 text-right">Change %</th>
                  <th className="py-2.5 px-2 text-right">Volume</th>
                  <th className="py-2.5 px-2 text-right">Open Interest</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-border/30">
                {futContracts.map((c) => (
                  <tr key={c.instrument_key} className="hover:bg-brand-active/15">
                    <td className="py-2.5 px-2 font-bold text-white">{c.trading_symbol}</td>
                    <td className="py-2.5 px-2 text-brand-muted">{c.expiry || '—'}</td>
                    <td className="py-2.5 px-2 text-brand-muted">{c.lot_size || '—'}</td>
                    <td className="py-2.5 px-2 text-right font-bold text-white">{c.ltp ? `₹${c.ltp.toLocaleString('en-IN')}` : '—'}</td>
                    <td className={`py-2.5 px-2 text-right font-bold ${(c.change_percent ?? 0) >= 0 ? 'text-brand-success' : 'text-brand-danger'}`}>
                      {c.change_percent !== null && c.change_percent !== undefined ? `${c.change_percent >= 0 ? '+' : ''}${c.change_percent}%` : '—'}
                    </td>
                    <td className="py-2.5 px-2 text-right text-brand-muted">{fmtInt(c.volume)}</td>
                    <td className="py-2.5 px-2 text-right text-brand-muted">{fmtInt(c.oi)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="py-12 text-center text-xs text-brand-muted">
              No active futures contracts loaded. Configure Upstox credentials to fetch live futures quotes.
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default FuturesOptions;
