import React from 'react';
import { motion } from 'framer-motion';

const FearGreedMeter = ({ score = 50, label = 'NEUTRAL' }) => {
  // Convert 0-100 score to needle rotation angle (-90deg to 90deg)
  const angle = (score / 100) * 180 - 90;

  // Colors for speedometer arc sectors
  const sectors = [
    { name: 'Extreme Fear', min: 0, max: 20, color: '#EF4444', text: 'text-red-500' },
    { name: 'Fear', min: 20, max: 40, color: '#F59E0B', text: 'text-amber-500' },
    { name: 'Neutral', min: 40, max: 60, color: '#EAB308', text: 'text-yellow-500' },
    { name: 'Greed', min: 60, max: 80, color: '#10B981', text: 'text-emerald-500' },
    { name: 'Extreme Greed', min: 80, max: 100, color: '#3B82F6', text: 'text-blue-500' },
  ];

  const getCurrentColorClass = () => {
    const current = sectors.find(s => score >= s.min && score <= s.max);
    return current ? current.text : 'text-yellow-500';
  };

  return (
    <div className="flex flex-col items-center justify-center p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Volatility Sentiment (Fear & Greed)</h3>
      
      <div className="relative w-48 h-28 flex items-end justify-center overflow-hidden">
        {/* Speedometer semi-circle track wrapper */}
        <svg viewBox="0 0 100 50" className="w-full h-full">
          <defs>
            <linearGradient id="meter-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#EF4444" /> {/* Extreme Fear */}
              <stop offset="25%" stopColor="#F59E0B" /> {/* Fear */}
              <stop offset="50%" stopColor="#EAB308" /> {/* Neutral */}
              <stop offset="75%" stopColor="#10B981" /> {/* Greed */}
              <stop offset="100%" stopColor="#3B82F6" /> {/* Extreme Greed */}
            </linearGradient>
          </defs>
          
          {/* Background Arc */}
          <path
            d="M 10 50 A 40 40 0 0 1 90 50"
            fill="none"
            stroke="#1E293B"
            strokeWidth="8"
            strokeLinecap="round"
          />
          
          {/* Color Arc Gradient */}
          <path
            d="M 10 50 A 40 40 0 0 1 90 50"
            fill="none"
            stroke="url(#meter-gradient)"
            strokeWidth="8"
            strokeLinecap="round"
          />
        </svg>

        {/* Animated Needle */}
        <motion.div 
          className="absolute bottom-0 origin-[bottom_center] w-1 h-20 bg-slate-100 rounded-full shadow-lg"
          style={{ 
            height: '42px', 
            bottom: '2px', 
            transformOrigin: '50% 100%' 
          }}
          initial={{ rotate: -90 }}
          animate={{ rotate: angle }}
          transition={{ type: 'spring', stiffness: 60, damping: 10, duration: 1.5 }}
        />

        {/* Needle Pin Center */}
        <div className="absolute bottom-0 w-4 h-4 rounded-full bg-brand-surface border-4 border-slate-100 shadow-md translate-y-1.5" />
      </div>

      {/* Label and Score */}
      <div className="text-center mt-3 space-y-1">
        <motion.div 
          className="text-4xl font-extrabold text-white tracking-tight"
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ duration: 0.5 }}
        >
          {score.toFixed(0)}
        </motion.div>
        <span className={`text-[10px] font-black uppercase tracking-wider ${getCurrentColorClass()}`}>
          {label}
        </span>
      </div>
    </div>
  );
};

export default FearGreedMeter;
