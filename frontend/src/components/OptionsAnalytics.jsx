import React from 'react';
import { FiSliders, FiTrendingUp, FiAnchor } from 'react-icons/fi';

const OptionsAnalytics = ({ data }) => {
  if (!data) {
    return (
      <div className="flex flex-col items-center justify-center p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full text-center text-xs text-brand-muted">
        Option chain analytics unavailable until Upstox credentials are connected.
      </div>
    );
  }

  const pcr = data.pcr;
  const max_pain = data.max_pain;
  const call_oi = data.call_oi ?? 0;
  const put_oi = data.put_oi ?? 0;
  const iv_rank = data.iv_rank;
  const expected_move = data.expected_move;

  const totalOI = call_oi + put_oi;
  const callPercentage = totalOI > 0 ? (call_oi / totalOI) * 100 : 50;
  const putPercentage = totalOI > 0 ? (put_oi / totalOI) * 100 : 50;

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-5">
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">NIFTY Options Volatility Analytics</h3>
        <span className="text-[9px] font-semibold text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded uppercase">
          {data.expiry_date ? `Expiry ${data.expiry_date}` : data.data_status || 'Upstox'}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3 flex flex-col justify-between">
              <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
                <FiSliders /> Put-Call Ratio (PCR)
              </span>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-xl font-extrabold text-white">{pcr !== null && pcr !== undefined ? Number(pcr).toFixed(2) : '—'}</span>
                {pcr !== null && pcr !== undefined && (
                  <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${pcr > 1.0 ? 'bg-brand-success/10 text-brand-success' : 'bg-brand-danger/10 text-brand-danger'}`}>
                    {pcr > 1.1 ? 'Bullish OI' : pcr < 0.8 ? 'Bearish OI' : 'Balanced'}
                  </span>
                )}
              </div>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3 flex flex-col justify-between">
              <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
                <FiAnchor /> Index Max Pain
              </span>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-xl font-extrabold text-white">{max_pain ? `₹${max_pain.toLocaleString('en-IN')}` : '—'}</span>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-4 space-y-2">
            <div className="flex justify-between items-center text-[10px]">
              <span className="font-bold text-brand-danger">Call OI (Resistance)</span>
              <span className="font-bold text-brand-success">Put OI (Support)</span>
            </div>
            <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden flex">
              <div className="h-full bg-brand-danger" style={{ width: `${callPercentage}%` }} />
              <div className="h-full bg-brand-success" style={{ width: `${putPercentage}%` }} />
            </div>
            <div className="flex justify-between items-center text-[9px] text-brand-muted">
              <span>{call_oi ? `${call_oi.toLocaleString('en-IN')} (${callPercentage.toFixed(0)}%)` : '—'}</span>
              <span>{put_oi ? `${put_oi.toLocaleString('en-IN')} (${putPercentage.toFixed(0)}%)` : '—'}</span>
            </div>
          </div>

          <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3">
            <div className="flex justify-between text-[9px] font-bold text-brand-muted uppercase">
              <span>52W VIX Rank</span>
              <span className="text-brand-warning">{iv_rank !== null && iv_rank !== undefined ? `${iv_rank}%` : '—'}</span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full mt-2 overflow-hidden">
              <div className="h-full bg-brand-warning" style={{ width: `${iv_rank ?? 0}%` }} />
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-4 space-y-3">
            <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
              <FiTrendingUp /> Implied Expected Move (NIFTY)
            </span>
            {expected_move ? (
              <>
                <div className="space-y-2">
                  <div className="flex justify-between items-center text-xs py-1 border-b border-brand-border/30">
                    <span className="text-brand-muted">Daily Range (1σ)</span>
                    <span className="font-extrabold text-white">± {expected_move.daily?.toFixed(1)} Pts</span>
                  </div>
                  <div className="flex justify-between items-center text-xs py-1 border-b border-brand-border/30">
                    <span className="text-brand-muted">Weekly Range</span>
                    <span className="font-extrabold text-white">± {expected_move.weekly?.toFixed(1)} Pts</span>
                  </div>
                  <div className="flex justify-between items-center text-xs py-1">
                    <span className="text-brand-muted">Monthly Range</span>
                    <span className="font-extrabold text-white">± {expected_move.monthly?.toFixed(1)} Pts</span>
                  </div>
                </div>
                <div className="text-[9px] text-brand-muted text-center pt-1">
                  Spot Price ₹{expected_move.underlying_price?.toLocaleString('en-IN')}
                </div>
              </>
            ) : (
              <p className="text-xs text-brand-muted py-4 text-center">Spot price unavailable</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default OptionsAnalytics;
