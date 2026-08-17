import React from 'react';
import { motion } from 'framer-motion';

const VolatilityGauge = ({ value = 14.25, status = 'NORMAL', description = '' }) => {
  // Normalize value between 5 and 35 for gauge calculation
  const minVix = 8;
  const maxVix = 35;
  const percentage = Math.min(100, Math.max(0, ((value - minVix) / (maxVix - minVix)) * 100));

  // Circular math
  const radius = 50;
  const stroke = 8;
  const normalizedRadius = radius - stroke * 2;
  const circumference = normalizedRadius * 2 * Math.PI;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  // Color mapping based on status
  const getColor = () => {
    switch (status.toUpperCase()) {
      case 'LOW':
        return { text: 'text-brand-primary', stroke: '#3B82F6', bg: 'bg-brand-primary/10', glow: 'shadow-blue-500/20' };
      case 'NORMAL':
        return { text: 'text-brand-success', stroke: '#10B981', bg: 'bg-brand-success/10', glow: 'shadow-emerald-500/20' };
      case 'HIGH':
        return { text: 'text-brand-warning', stroke: '#F59E0B', bg: 'bg-brand-warning/10', glow: 'shadow-amber-500/20' };
      case 'EXTREME':
        return { text: 'text-brand-danger', stroke: '#EF4444', bg: 'bg-brand-danger/10', glow: 'shadow-red-500/20' };
      default:
        return { text: 'text-brand-success', stroke: '#10B981', bg: 'bg-brand-success/10', glow: 'shadow-emerald-500/20' };
    }
  };

  const style = getColor();

  return (
    <div className="flex flex-col items-center justify-center p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">India VIX Intensity</h3>
      
      <div className="relative flex items-center justify-center h-32 w-32">
        {/* Glow backdrop filter */}
        <div className={`absolute inset-4 rounded-full filter blur-xl opacity-30 ${style.bg}`} />
        
        {/* SVG Circle Gauge */}
        <svg className="w-full h-full transform -rotate-90">
          {/* Background circle track */}
          <circle
            className="text-slate-800"
            strokeWidth={stroke}
            stroke="currentColor"
            fill="transparent"
            r={normalizedRadius}
            cx={radius}
            cy={radius}
            className="origin-center translate-x-[16px] translate-y-[16px]"
          />
          {/* Active progress circle indicator */}
          <motion.circle
            stroke={style.stroke}
            strokeWidth={stroke}
            fill="transparent"
            r={normalizedRadius}
            cx={radius}
            cy={radius}
            className="origin-center translate-x-[16px] translate-y-[16px] stroke-linecap-round"
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset }}
            transition={{ duration: 1.2, ease: 'easeOut' }}
            style={{
              strokeDasharray: circumference,
            }}
          />
        </svg>
        
        {/* Center label */}
        <div className="absolute flex flex-col items-center justify-center text-center">
          <motion.span 
            className="text-3xl font-black text-white leading-none"
            initial={{ scale: 0.5, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          >
            {value.toFixed(2)}
          </motion.span>
          <span className={`text-[10px] font-black uppercase mt-1 px-2 py-0.5 rounded-full ${style.bg} ${style.text} tracking-wider`}>
            {status}
          </span>
        </div>
      </div>
      
      <p className="text-[10px] text-brand-muted text-center leading-relaxed mt-4 max-w-[200px]">
        {description || 'System scanning market volatility layers.'}
      </p>
    </div>
  );
};

export default VolatilityGauge;
