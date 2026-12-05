import React from 'react';
import { motion } from 'framer-motion';

const FearGreedMeter = ({ score = null, label = 'UNAVAILABLE' }) => {
  const numScore = score !== null && score !== undefined && !isNaN(score) ? Number(score) : null;
  const angle = numScore !== null ? (numScore / 100) * 180 - 90 : -90;

  const sectors = [
    { min: 0, max: 20, text: 'text-red-500' },
    { min: 20, max: 40, text: 'text-amber-500' },
    { min: 40, max: 60, text: 'text-yellow-500' },
    { min: 60, max: 80, text: 'text-emerald-500' },
    { min: 80, max: 100, text: 'text-blue-500' },
  ];

  const getCurrentColorClass = () => {
    if (numScore === null) return 'text-brand-muted';
    const current = sectors.find((s) => numScore >= s.min && numScore <= s.max);
    return current ? current.text : 'text-yellow-500';
  };

  return (
    <div className="flex flex-col items-center justify-center p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">VIX Implied Fear &amp; Greed</h3>

      <div className="relative w-48 h-28 flex items-end justify-center overflow-hidden">
        <svg viewBox="0 0 100 50" className="w-full h-full">
          <defs>
            <linearGradient id="meter-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#EF4444" />
              <stop offset="25%" stopColor="#F59E0B" />
              <stop offset="50%" stopColor="#EAB308" />
              <stop offset="75%" stopColor="#10B981" />
              <stop offset="100%" stopColor="#3B82F6" />
            </linearGradient>
          </defs>
          <path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="#1E293B" strokeWidth="8" strokeLinecap="round" />
          <path d="M 10 50 A 40 40 0 0 1 90 50" fill="none" stroke="url(#meter-gradient)" strokeWidth="8" strokeLinecap="round" />
        </svg>

        <motion.div
          className="absolute bottom-0 origin-[bottom_center] w-1 bg-slate-100 rounded-full shadow-lg"
          style={{ height: '42px', bottom: '2px', transformOrigin: '50% 100%' }}
          initial={{ rotate: -90 }}
          animate={{ rotate: angle }}
          transition={{ type: 'spring', stiffness: 60, damping: 12 }}
        />
        <div className="absolute bottom-0 w-4 h-4 rounded-full bg-brand-surface border-4 border-slate-100 shadow-md translate-y-1.5" />
      </div>

      <div className="text-center mt-3 space-y-1">
        <div className="text-4xl font-extrabold text-white tracking-tight">
          {numScore !== null ? numScore.toFixed(0) : '—'}
        </div>
        <span className={`text-[10px] font-black uppercase tracking-wider ${getCurrentColorClass()}`}>
          {label}
        </span>
      </div>
    </div>
  );
};

export default FearGreedMeter;
