import React from 'react';
import { motion } from 'framer-motion';

const MarketBreadth = ({ advances = 25, declines = 25 }) => {
  const total = advances + declines;
  const advancesPercentage = total > 0 ? (advances / total) * 100 : 50;
  const declinesPercentage = total > 0 ? (declines / total) * 100 : 50;

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full justify-between">
      <div>
        <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Nifty 50 Market Breadth</h3>

        <div className="space-y-3">
          <div className="flex justify-between items-center text-xs">
            <span className="font-extrabold text-brand-success">Advances: {advances}</span>
            <span className="font-extrabold text-brand-danger">Declines: {declines}</span>
          </div>

          <div className="h-3 w-full bg-slate-800 rounded-full overflow-hidden flex">
            <motion.div 
              className="h-full bg-brand-success" 
              initial={{ width: 0 }}
              animate={{ width: `${advancesPercentage}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
            <motion.div 
              className="h-full bg-brand-danger" 
              initial={{ width: 0 }}
              animate={{ width: `${declinesPercentage}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
          </div>

          <div className="flex justify-between items-center text-[9px] text-brand-muted mt-1.5">
            <span>Bullish Momentum ({advancesPercentage.toFixed(0)}%)</span>
            <span>Bearish Retracement ({declinesPercentage.toFixed(0)}%)</span>
          </div>
        </div>
      </div>

      <div className="text-[9px] text-brand-muted mt-4 border-t border-brand-border/40 pt-3">
        Breadth shows the ratio of advancing stocks versus declining stocks within the Nifty 50 basket.
      </div>
    </div>
  );
};

export default MarketBreadth;
