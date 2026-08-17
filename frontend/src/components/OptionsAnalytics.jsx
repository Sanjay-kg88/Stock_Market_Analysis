import React from 'react';
import { motion } from 'framer-motion';
import { FiSliders, FiTrendingUp, FiActivity, FiAnchor } from 'react-icons/fi';

const OptionsAnalytics = ({ data = {} }) => {
  const {
    pcr = 1.05,
    max_pain = 22400,
    call_oi = 15400000,
    put_oi = 16170000,
    oi_change_percent = 2.45,
    iv_rank = 32.10,
    iv_percentile = 28.50,
    gamma_exposure = 15.6,
    expected_move = { underlying_price: 22350, daily: 145.20, weekly: 384.50, monthly: 768.10 }
  } = data;

  const totalOI = call_oi + put_oi;
  const callPercentage = totalOI > 0 ? (call_oi / totalOI) * 100 : 50;
  const putPercentage = totalOI > 0 ? (put_oi / totalOI) * 100 : 50;

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-5">
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">Options Volatility Analytics</h3>
        <span className="text-[9px] font-semibold text-brand-success bg-brand-success/10 px-2 py-0.5 rounded uppercase">Live Derivatives</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left column: Key derivatives statistics */}
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            {/* PCR */}
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3 flex flex-col justify-between">
              <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
                <FiSliders /> Put-Call Ratio (PCR)
              </span>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-xl font-extrabold text-white">{pcr.toFixed(2)}</span>
                <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${pcr > 1.0 ? 'bg-brand-success/10 text-brand-success' : 'bg-brand-danger/10 text-brand-danger'}`}>
                  {pcr > 1.1 ? 'Overbought' : (pcr < 0.8 ? 'Oversold' : 'Neutral')}
                </span>
              </div>
            </div>
            {/* Max Pain */}
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3 flex flex-col justify-between">
              <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
                <FiAnchor /> Index Max Pain
              </span>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-xl font-extrabold text-white">₹{max_pain.toLocaleString()}</span>
                <span className="text-[9px] font-bold text-brand-muted">Target Magnet</span>
              </div>
            </div>
          </div>

          {/* Open Interest distribution bar */}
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
              <span>{call_oi.toLocaleString()} ({callPercentage.toFixed(0)}%)</span>
              <span className={oi_change_percent >= 0 ? 'text-brand-success' : 'text-brand-danger'}>
                {oi_change_percent >= 0 ? '+' : ''}{oi_change_percent}% Change
              </span>
              <span>{put_oi.toLocaleString()} ({putPercentage.toFixed(0)}%)</span>
            </div>
          </div>

          {/* IV metrics: Percentile and Rank */}
          <div className="grid grid-cols-2 gap-4">
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3">
              <div className="flex justify-between text-[9px] font-bold text-brand-muted uppercase">
                <span>IV Rank</span>
                <span className="text-brand-warning">{iv_rank}%</span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-brand-warning" style={{ width: `${iv_rank}%` }} />
              </div>
            </div>
            <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3">
              <div className="flex justify-between text-[9px] font-bold text-brand-muted uppercase">
                <span>IV Percentile</span>
                <span className="text-brand-success">{iv_percentile}%</span>
              </div>
              <div className="h-1.5 w-full bg-slate-800 rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-brand-success" style={{ width: `${iv_percentile}%` }} />
              </div>
            </div>
          </div>
        </div>

        {/* Right column: Expected moves & Gamma Exposure */}
        <div className="space-y-4">
          <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-4 space-y-3">
            <span className="text-[9px] font-bold text-brand-muted uppercase flex items-center gap-1">
              <FiTrendingUp /> Volatility Expected Move (NIFTY)
            </span>
            
            <div className="space-y-2">
              <div className="flex justify-between items-center text-xs py-1 border-b border-brand-border/30">
                <span className="text-brand-muted">Daily Range</span>
                <span className="font-extrabold text-white">± {expected_move.daily.toFixed(1)} Pts</span>
              </div>
              <div className="flex justify-between items-center text-xs py-1 border-b border-brand-border/30">
                <span className="text-brand-muted">Weekly Range</span>
                <span className="font-extrabold text-white">± {expected_move.weekly.toFixed(1)} Pts</span>
              </div>
              <div className="flex justify-between items-center text-xs py-1">
                <span className="text-brand-muted">Monthly Range</span>
                <span className="font-extrabold text-white">± {expected_move.monthly.toFixed(1)} Pts</span>
              </div>
            </div>
            <div className="text-[9px] text-brand-muted text-center pt-1">
              Based on VIX {iv_rank}% / Spot Price ₹{expected_move.underlying_price.toLocaleString()}
            </div>
          </div>

          {/* Gamma Exposure (GEX) Gauge bar */}
          <div className="rounded-xl border border-brand-border bg-brand-bg/50 p-3">
            <div className="flex justify-between text-[9px] font-bold text-brand-muted uppercase mb-2">
              <span>Gamma Exposure (GEX) Profile</span>
              <span className={gamma_exposure >= 0 ? 'text-brand-primary' : 'text-brand-danger'}>
                {gamma_exposure >= 0 ? 'Short Squeeze Zone' : 'Volatility Acceleration Zone'}
              </span>
            </div>
            
            <div className="h-3 w-full bg-slate-800 rounded-full relative overflow-hidden flex items-center">
              <div className="absolute left-1/2 w-0.5 h-full bg-slate-600 z-10" />
              {gamma_exposure >= 0 ? (
                <div 
                  className="h-full bg-brand-primary absolute left-1/2" 
                  style={{ width: `${Math.min(50, (gamma_exposure / 100) * 50)}%` }} 
                />
              ) : (
                <div 
                  className="h-full bg-brand-danger absolute right-1/2" 
                  style={{ width: `${Math.min(50, (Math.abs(gamma_exposure) / 100) * 50)}%` }} 
                />
              )}
            </div>
            <div className="flex justify-between items-center text-[9px] text-brand-muted mt-1.5">
              <span>Short Gamma (Panic)</span>
              <span className="text-white font-extrabold">{gamma_exposure > 0 ? '+' : ''}{gamma_exposure.toFixed(1)} Cr</span>
              <span>Long Gamma (Stable)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default OptionsAnalytics;
