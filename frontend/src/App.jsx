import React from 'react';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { StockProvider } from './context/StockContext';
import AppRoutes from './routes/AppRoutes';

function App() {
  return (
    <AuthProvider>
      <ThemeProvider>
        <StockProvider>
          <AppRoutes />
        </StockProvider>
      </ThemeProvider>
    </AuthProvider>
  );
}

export default App;
