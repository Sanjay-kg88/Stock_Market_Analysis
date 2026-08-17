import React, { createContext, useState, useEffect, useContext } from 'react';
import { useAuth } from './AuthContext';

const ThemeContext = createContext(null);

export const ThemeProvider = ({ children }) => {
  const { user, updateUserSettings } = useAuth();
  const [theme, setTheme] = useState('dark');

  // Load theme preference on load
  useEffect(() => {
    const savedTheme = localStorage.getItem('theme');
    const userTheme = user?.settings?.theme;
    const initialTheme = userTheme || savedTheme || 'dark';
    
    setTheme(initialTheme);
    applyTheme(initialTheme);
  }, [user]);

  const applyTheme = (mode) => {
    const root = window.document.documentElement;
    if (mode === 'dark') {
      root.classList.add('dark');
      root.style.colorScheme = 'dark';
    } else {
      root.classList.remove('dark');
      root.style.colorScheme = 'light';
    }
  };

  const toggleTheme = async () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    applyTheme(newTheme);
    localStorage.setItem('theme', newTheme);

    // Persist to user settings if logged in
    if (user) {
      try {
        await updateUserSettings({ theme: newTheme });
      } catch (err) {
        console.error('Failed to save theme setting to DB:', err);
      }
    }
  };

  return (
    <ThemeContext.Provider value={{ theme, isDark: theme === 'dark', toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
