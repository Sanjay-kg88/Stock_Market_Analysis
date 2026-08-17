import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { changePassword } from '../../services/authService';
import { 
  FiUser, 
  FiSettings, 
  FiLock, 
  FiCheck,
  FiBell
} from 'react-icons/fi';

const Profile = () => {
  const { user, updateUserSettings } = useAuth();
  const { theme, toggleTheme } = useTheme();

  // Password fields
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  
  const [pwdError, setPwdError] = useState('');
  const [pwdSuccess, setPwdSuccess] = useState('');
  const [pwdLoading, setPwdLoading] = useState(false);

  // Settings preferences fields
  const [currency, setCurrency] = useState(user?.settings?.currency || 'INR');
  const [notifications, setNotifications] = useState(user?.settings?.notifications ?? true);
  const [chartPref, setChartPref] = useState(user?.settings?.chart_preference || 'candlestick');
  const [timeframePref, setTimeframePref] = useState(user?.settings?.default_timeframe || '1D');
  
  const [settingsSuccess, setSettingsSuccess] = useState('');
  const [settingsError, setSettingsError] = useState('');

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setPwdError('');
    setPwdSuccess('');
    
    if (newPassword.length < 6) {
      setPwdError('New password must be at least 6 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwdError('Passwords do not match.');
      return;
    }

    setPwdLoading(true);
    try {
      await changePassword(oldPassword, newPassword);
      setPwdSuccess('Password updated successfully!');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setPwdError(err.response?.data?.error || 'Password update failed.');
    } finally {
      setPwdLoading(false);
    }
  };

  const handleSettingsSave = async (e) => {
    e.preventDefault();
    setSettingsSuccess('');
    setSettingsError('');
    
    const newSettings = {
      currency,
      notifications,
      chart_preference: chartPref,
      default_timeframe: timeframePref
    };

    try {
      await updateUserSettings(newSettings);
      setSettingsSuccess('Preferences updated successfully!');
      setTimeout(() => setSettingsSuccess(''), 2000);
    } catch (err) {
      setSettingsError(err || 'Failed to update preferences.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white">Profile & Preferences</h2>
        <p className="text-xs text-brand-muted">Manage your profile credentials, platform settings, and security credentials.</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* User Card */}
        <div className="rounded-xl border border-brand-border bg-brand-surface p-6 flex flex-col items-center justify-center text-center">
          <div className="flex h-20 w-20 items-center justify-center rounded-full bg-brand-primary/10 border-2 border-brand-primary text-brand-primary text-3xl font-extrabold mb-4 shadow">
            {user?.username?.substring(0, 2).toUpperCase() || 'U'}
          </div>
          <h3 className="text-base font-bold text-white mb-1">{user?.username}</h3>
          <p className="text-xs text-brand-muted mb-4">{user?.email}</p>
          
          <div className="w-full border-t border-brand-border/40 pt-4 text-left text-[11px] space-y-2">
            <div className="flex justify-between">
              <span className="text-brand-muted">Account Registered:</span>
              <span className="font-semibold text-brand-text">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-brand-muted">Terminal Theme:</span>
              <span className="font-semibold text-brand-text uppercase">{theme} mode</span>
            </div>
          </div>
        </div>

        {/* Platform Settings Preferences */}
        <div className="lg:col-span-2 rounded-xl border border-brand-border bg-brand-surface p-6">
          <div className="flex items-center gap-2 text-sm font-bold text-white mb-4">
            <FiSettings className="text-brand-primary text-lg" />
            General Platform Settings
          </div>
          
          {settingsSuccess && (
            <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">
              {settingsSuccess}
            </div>
          )}
          {settingsError && (
            <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">
              {settingsError}
            </div>
          )}

          <form onSubmit={handleSettingsSave} className="space-y-4 text-xs">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Currency */}
              <div>
                <label className="block text-brand-muted mb-1.5 font-semibold">Active Currency</label>
                <select
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                >
                  <option value="INR">Indian Rupee (₹)</option>
                  <option value="USD">US Dollar ($)</option>
                  <option value="EUR">Euro (€)</option>
                </select>
              </div>

              {/* Timeframe */}
              <div>
                <label className="block text-brand-muted mb-1.5 font-semibold">Default Chart Timeframe</label>
                <select
                  value={timeframePref}
                  onChange={(e) => setTimeframePref(e.target.value)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                >
                  <option value="1D">1 Day (Intraday)</option>
                  <option value="1W">1 Week</option>
                  <option value="1M">1 Month</option>
                  <option value="1Y">1 Year</option>
                  <option value="MAX">Maximum Historical</option>
                </select>
              </div>

              {/* Chart type */}
              <div>
                <label className="block text-brand-muted mb-1.5 font-semibold">Default Chart Layout</label>
                <select
                  value={chartPref}
                  onChange={(e) => setChartPref(e.target.value)}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                >
                  <option value="candlestick">Candlestick Style</option>
                  <option value="line">Line Graph Style</option>
                </select>
              </div>

              {/* Theme Toggle option */}
              <div>
                <label className="block text-brand-muted mb-1.5 font-semibold">Color Scheme Theme</label>
                <button
                  type="button"
                  onClick={toggleTheme}
                  className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text font-semibold hover:bg-brand-active text-left flex items-center justify-between"
                >
                  <span>Toggle Theme Mode</span>
                  <span className="text-[10px] font-bold bg-brand-primary/10 text-brand-primary px-2 py-0.5 rounded uppercase">
                    {theme}
                  </span>
                </button>
              </div>
            </div>

            {/* Notifications Toggle */}
            <div className="flex items-center gap-3 pt-2">
              <input
                type="checkbox"
                id="notifications-toggle"
                checked={notifications}
                onChange={(e) => setNotifications(e.target.checked)}
                className="h-4 w-4 rounded border-brand-border bg-brand-bg text-brand-primary focus:ring-brand-primary/20"
              />
              <label htmlFor="notifications-toggle" className="text-brand-text font-semibold select-none flex items-center gap-1">
                <FiBell className="text-brand-primary" /> Enable Real-time Volatility Price Alerts
              </label>
            </div>

            <div className="pt-2">
              <button
                type="submit"
                className="rounded bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95 transition-colors"
              >
                Save Preferences
              </button>
            </div>
          </form>
        </div>

        {/* Password Security settings */}
        <div className="lg:col-span-3 rounded-xl border border-brand-border bg-brand-surface p-6">
          <div className="flex items-center gap-2 text-sm font-bold text-white mb-4">
            <FiLock className="text-brand-primary text-lg" />
            Security & Password Change
          </div>

          {pwdSuccess && (
            <div className="mb-4 rounded bg-brand-success/15 border border-brand-success p-3 text-center text-xs text-brand-success">
              {pwdSuccess}
            </div>
          )}
          {pwdError && (
            <div className="mb-4 rounded bg-brand-danger/15 border border-brand-danger p-3 text-center text-xs text-brand-danger">
              {pwdError}
            </div>
          )}

          <form onSubmit={handlePasswordSubmit} className="space-y-4 text-xs max-w-md">
            <div>
              <label className="block text-brand-muted mb-1.5 font-semibold">Current Password</label>
              <input
                type="password"
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                required
              />
            </div>

            <div>
              <label className="block text-brand-muted mb-1.5 font-semibold">New Secure Password</label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                required
              />
            </div>

            <div>
              <label className="block text-brand-muted mb-1.5 font-semibold">Confirm New Password</label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded bg-brand-bg border border-brand-border px-3 py-2 text-brand-text outline-none focus:border-brand-primary"
                required
              />
            </div>

            <div>
              <button
                type="submit"
                disabled={pwdLoading}
                className="rounded bg-brand-primary px-4 py-2 text-xs font-bold text-white hover:bg-brand-primary/95 disabled:opacity-50 transition-colors"
              >
                {pwdLoading ? 'Processing...' : 'Change Password'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default Profile;
