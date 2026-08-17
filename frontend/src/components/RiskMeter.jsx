import React from 'react';
import { motion } from 'framer-motion';

const RiskMeter = ({ score = 50, level = 'MEDIUM', beta = 1.08, drawdown = '-8.5%' }) => {
  const getLevelColor = () => {
    switch (level.toUpperCase()) {
      case 'LOW':
        return 'text-brand-success bg-brand-success/10 border-brand-success/20';
      case 'MEDIUM':
        return 'text-brand-warning bg-brand-warning/10 border-brand-warning/20';
      case 'HIGH':
        return 'text-brand-danger bg-brand-danger/10 border-brand-danger/20';
      case 'CRITICAL':
        return 'text-red-500 bg-red-500/10 border-red-500/20 animate-pulse';
      default:
        return 'text-brand-warning bg-brand-warning/10 border-brand-warning/20';
    }
  };

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Portfolio Risk Engine</h3>

      <div className="flex items-center gap-4">
        {/* Animated Bar Gauge */}
        <div className="flex-1 space-y-2">
          <div className="flex justify-between items-center text-[10px]">
            <span className="text-brand-muted uppercase font-bold">Risk Exposure Score</span>
            <span className="text-white font-extrabold">{score.toFixed(1)}/100</span>
          </div>
          <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
            <motion.div 
              className={`h-full ${score > 75 ? 'bg-brand-danger' : (score > 50 ? 'bg-brand-warning' : 'bg-brand-success')}`}
              initial={{ width: 0 }}
              animate={{ width: `${score}%` }}
              transition={{ duration: 1, ease: 'easeOut' }}
            />
          </div>
        </div>

        {/* Status Badge */}
        <span className={`text-[10px] font-black uppercase px-2.5 py-1 rounded-lg border tracking-wider ${getLevelColor()}`}>
          {level}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-4 mt-5 border-t border-brand-border/40 pt-4 text-xs">
        <div>
          <span className="text-[9px] font-bold text-brand-muted uppercase block">Average Portfolio Beta</span>
          <span className="text-white font-extrabold block mt-0.5">{beta.toFixed(2)}</span>
        </div>
        <div>
          <span className="text-[9px] font-bold text-brand-muted uppercase block">Stress Test Drawdown</span>
          <span className="text-brand-danger font-extrabold block mt-0.5">{drawdown}</span>
        </div>
      </div>
    </div>
  );
};

export default RiskMeter;
