import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  FiLayout, 
  FiBarChart2, 
  FiBriefcase, 
  FiEye, 
  FiCpu, 
  FiBookOpen, 
  FiMessageSquare, 
  FiUser, 
  FiLayers,
  FiLogOut 
} from 'react-icons/fi';

const Sidebar = () => {
  const { logout, user } = useAuth();
  const navigate = useNavigate();

  const navItems = [
    { name: 'Market Overview', path: '/', icon: <FiLayout /> },
    { name: 'Stock Analysis', path: '/stocks', icon: <FiBarChart2 /> },
    { name: 'F&O & Option Chain', path: '/fno', icon: <FiLayers /> },
    { name: 'My Portfolio', path: '/portfolio', icon: <FiBriefcase /> },
    { name: 'Watchlist', path: '/watchlist', icon: <FiEye /> },
    { name: 'ML Predictions', path: '/predictions', icon: <FiCpu /> },
    { name: 'Sentiment & News', path: '/news', icon: <FiBookOpen /> },
    { name: 'AI Assistant', path: '/assistant', icon: <FiMessageSquare /> },
    { name: 'Profile Settings', path: '/profile', icon: <FiUser /> },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <aside className="fixed left-0 top-0 z-20 flex h-screen w-64 flex-col border-r border-brand-border bg-brand-surface text-brand-text">
      {/* Platform Title */}
      <div className="flex h-16 items-center justify-center border-b border-brand-border px-6">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-primary text-white font-extrabold text-base">
            V
          </div>
          <div>
            <h1 className="text-sm font-black tracking-tight leading-none text-white">VOLATIQ</h1>
            <span className="text-[9px] font-bold tracking-wider text-brand-primary uppercase">VIX Analytics</span>
          </div>
        </div>
      </div>

      {/* Nav List */}
      <nav className="flex-1 space-y-1 px-4 py-6">
        {navItems.map((item) => (
          <NavLink
            key={item.name}
            to={item.path}
            className={({ isActive }) => 
              `flex items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium transition-all ${
                isActive 
                  ? 'bg-brand-primary/10 text-brand-primary border-l-4 border-brand-primary pl-3' 
                  : 'text-brand-muted hover:bg-brand-active hover:text-brand-text'
              }`
            }
          >
            <span className="text-lg">{item.icon}</span>
            {item.name}
          </NavLink>
        ))}
      </nav>

      {/* User Footer Profile */}
      <div className="border-t border-brand-border p-4 bg-brand-bg/50">
        <div className="flex items-center gap-3 mb-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-active text-brand-primary font-semibold text-sm">
            {user?.username?.substring(0, 2).toUpperCase() || 'U'}
          </div>
          <div className="truncate">
            <p className="text-xs font-semibold text-brand-text leading-none mb-1">{user?.username}</p>
            <p className="text-[10px] text-brand-muted truncate leading-none">{user?.email}</p>
          </div>
        </div>
        
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-3 rounded-lg px-4 py-2.5 text-xs font-semibold text-brand-danger hover:bg-brand-danger/10 transition-colors"
        >
          <FiLogOut className="text-sm" />
          Log Out
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
