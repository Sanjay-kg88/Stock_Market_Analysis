import React from 'react';

const VolatilityCalendar = ({ events = [] }) => {
  const getImpactColor = (impact) => {
    switch (impact.toUpperCase()) {
      case 'HIGH':
        return 'text-brand-danger bg-brand-danger/10';
      case 'MEDIUM':
        return 'text-brand-warning bg-brand-warning/10';
      default:
        return 'text-brand-success bg-brand-success/10';
    }
  };

  return (
    <div className="flex flex-col p-6 rounded-2xl border border-brand-border bg-brand-surface/40 backdrop-blur-md shadow-lg h-full">
      <h3 className="text-xs font-bold tracking-wider text-brand-muted uppercase mb-4">Volatility Event Calendar</h3>

      <div className="overflow-y-auto max-h-[220px] space-y-2.5">
        {events.map((e, idx) => (
          <div key={idx} className="flex items-start justify-between p-2.5 rounded-xl border border-brand-border bg-brand-bg/40 text-xs">
            <div className="space-y-1 max-w-[70%]">
              <div className="flex items-center gap-2">
                <span className="font-bold text-white leading-none">{e.event}</span>
                <span className={`text-[8px] font-black px-1.5 py-0.5 rounded ${getImpactColor(e.impact)}`}>
                  {e.impact}
                </span>
              </div>
              <p className="text-[10px] text-brand-muted leading-snug">{e.description}</p>
            </div>
            <span className="text-[10px] font-extrabold text-brand-primary">{e.date}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default VolatilityCalendar;
