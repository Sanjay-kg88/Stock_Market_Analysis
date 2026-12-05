import React from 'react';
import { motion } from 'framer-motion';

const SectorHeatmap = ({ sectors = [] }) => {
  const getSectorStyle = (chg) => {
    if (chg >= 2.0) return 'bg-emerald-600/80 border-emerald-500/30 text-white';
    if (chg >= 0.5) return 'bg-emerald-600/40 border-emerald-500/20 text-slate-100';
    if (chg >= 0) return 'bg-emerald-600/15 border-emerald-500/10 text-emerald-400';
    if (chg <= -2.0) return 'bg-rose-600/80 border-rose-500/30 text-white';
    if (chg <= -0.5) return 'bg-rose-600/40 border-rose-500/20 text-slate-100';
    return 'bg-rose-600/15 border-rose-500/10 text-rose-400';
  };

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase">Sector Volatility Heatmap</h3>
        <span className="text-[9px] font-semibold text-brand-primary bg-brand-primary/10 px-2 py-0.5 rounded">NSE Indices Weights</span>
      </div>

      {sectors.length === 0 ? (
        <div className="flex-1 flex items-center justify-center py-8 text-xs text-brand-muted">
          Sectoral index quotes unavailable until Upstox is connected.
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
          {sectors.map((sec, idx) => {
            const chg = Number(sec.change_percent ?? 0);
            const style = getSectorStyle(chg);
            return (
              <motion.div
                key={sec.sector}
                className={`rounded-xl p-3 border flex flex-col justify-between h-20 transition-all ${style}`}
                whileHover={{ scale: 1.05, filter: 'brightness(1.15)' }}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: idx * 0.04 }}
              >
                <div className="flex justify-between items-start">
                  <span className="text-[10px] font-extrabold uppercase truncate max-w-[80px]" title={sec.sector}>
                    {sec.sector}
                  </span>
                  <span className="text-[8px] opacity-75 font-bold">{sec.value ? Number(sec.value).toLocaleString('en-IN') : ''}</span>
                </div>
                <div className="flex justify-between items-end mt-2">
                  <span className="text-sm font-black tracking-tight">
                    {chg >= 0 ? '+' : ''}{chg.toFixed(2)}%
                  </span>
                  <span className="text-[8px] tracking-wide font-black uppercase">
                    {chg >= 0 ? 'Bull' : 'Bear'}
                  </span>
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default SectorHeatmap;
