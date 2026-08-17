import React from 'react';
import Sidebar from './Sidebar';
import Navbar from './Navbar';
import Footer from './Footer';

const Layout = ({ children }) => {
  return (
    <div className="min-h-screen bg-brand-bg text-brand-text font-sans">
      {/* Sidebar Navigation */}
      <Sidebar />

      {/* Main Content Area */}
      <div className="pl-64 flex flex-col min-h-screen">
        {/* Top Header */}
        <Navbar />

        {/* Dynamic Page Content */}
        <main className="flex-1 mt-16 p-8 overflow-y-auto">
          {children}
        </main>

        {/* Global Footer */}
        <Footer />
      </div>
    </div>
  );
};

export default Layout;
