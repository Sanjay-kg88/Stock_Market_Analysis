import React from 'react';
import { motion } from 'framer-motion';

const VolatilityGauge = ({ value = null, status = 'UNAVAILABLE', description = '' }) => {
  const numVal = value !== null && value !== undefined && !isNaN(value) ? Number(value) : null;
  const minVix = 8;
  const maxVix = 35;
  const percentage = numVal !== null ? Math.min(100, Math.max(0, ((numVal - minVix) / (maxVix - minVix)) * 100)) : 0;

  const radius = 50;
  const stroke = 8;
  const normalizedRadius = radius - stroke * 2;
  const circumference = normalizedRadius * 2 * Math.PI;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  const getColor = () => {
    switch (String(status).toUpperCase()) {
      case 'LOW':
        return { text: 'text-brand-primary', stroke: '#3B82F6', bg: 'bg-brand-primary/10' };
      case 'NORMAL':
      case 'MODERATE':
        return { text: 'text-brand-success', stroke: '#10B981', bg: 'bg-brand-success/10' };
      case 'HIGH':
      case 'ELEVATED':
        return { text: 'text-brand-warning', stroke: '#F59E0B', bg: 'bg-brand-warning/10' };
      case 'EXTREME':
        return { text: 'text-brand-danger', stroke: '#EF4444', bg: 'bg-brand-danger/10' };
      default:
        return { text: 'text-brand-muted', stroke: '#64748B', bg: 'bg-brand-bg' };
    }
  };

  const style = getColor();

  return (
    <div className="flex flex-col items-center justify-center p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">India VIX Intensity</h3>

      <div className="relative flex items-center justify-center h-32 w-32">
        <div className={`absolute inset-4 rounded-full filter blur-xl opacity-30 ${style.bg}`} />
        <svg className="w-full h-full transform -rotate-90">
          <circle
            strokeWidth={stroke}
            stroke="currentColor"
            fill="transparent"
            r={normalizedRadius}
            cx={radius}
            cy={radius}
            className="text-slate-800 origin-center translate-x-[16px] translate-y-[16px]"
          />
          <motion.circle
            stroke={style.stroke}
            strokeWidth={stroke}
            fill="transparent"
            r={normalizedRadius}
            cx={radius}
            cy={radius}
            className="origin-center translate-x-[16px] translate-y-[16px]"
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset }}
            transition={{ duration: 0.9, ease: 'easeOut' }}
            style={{ strokeDasharray: circumference }}
          />
        </svg>

        <div className="absolute flex flex-col items-center justify-center text-center">
          <span className="text-3xl font-black text-white leading-none">
            {numVal !== null ? numVal.toFixed(2) : '—'}
          </span>
          <span className={`text-[9px] font-black uppercase mt-1 px-2 py-0.5 rounded-full ${style.bg} ${style.text} tracking-wider`}>
            {status}
          </span>
        </div>
      </div>

      <p className="text-[10px] text-brand-muted text-center leading-relaxed mt-4 max-w-[220px]">
        {description || 'Connect Upstox credentials for live India VIX classification.'}
      </p>
    </div>
  );
};

export default VolatilityGauge;
