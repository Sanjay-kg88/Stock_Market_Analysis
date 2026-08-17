import React from 'react';

const Footer = () => {
  const year = new Date().getFullYear();
  return (
    <footer className="w-full py-4 text-center text-[10px] text-brand-muted border-t border-brand-border bg-brand-bg mt-auto">
      <div className="flex flex-col md:flex-row items-center justify-between px-8 gap-2">
        <p>© {year} VOLATIQ | India VIX Analytics Platform. MCA Final Year Project.</p>
        <div className="flex gap-4">
          <a href="#" className="hover:text-brand-primary">Terms of Service</a>
          <a href="#" className="hover:text-brand-primary">Privacy Policy</a>
          <a href="#" className="hover:text-brand-primary">Data Disclaimer</a>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
