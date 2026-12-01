import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { LoginPage } from './pages/LoginPage';
import { FarmerDashboard } from './pages/FarmerDashboard';
import { BatchCreatePage } from './pages/BatchCreatePage';
import { MarketIntelligencePage } from './pages/MarketIntelligencePage';
import { ColdChainPage } from './pages/ColdChainPage';
import { MarketplacePage } from './pages/MarketplacePage';
import { LogisticsPage } from './pages/LogisticsPage';
import { FinancePage } from './pages/FinancePage';
import { TraceabilityPage } from './pages/TraceabilityPage';
import { AdminPage } from './pages/AdminPage';
import { UserToken } from './types';

export const App: React.FC = () => {
  const [userEmail, setUserEmail] = useState<string | null>(localStorage.getItem('agrilink_email'));
  const [userRole, setUserRole] = useState<string | null>(localStorage.getItem('agrilink_role'));

  const handleAuth = (tok: UserToken) => {
    setUserEmail(tok.email);
    setUserRole(tok.role);
  };

  const handleLogout = () => {
    localStorage.removeItem('agrilink_token');
    localStorage.removeItem('agrilink_email');
    localStorage.removeItem('agrilink_role');
    setUserEmail(null);
    setUserRole(null);
  };

  return (
    <BrowserRouter>
      <div className="layout">
        <Navbar userEmail={userEmail} userRole={userRole} onLogout={handleLogout} />
        <main className="main">
          <Routes>
            <Route path="/" element={<FarmerDashboard />} />
            <Route path="/login" element={<LoginPage onAuthSuccess={handleAuth} />} />
            <Route path="/batches/new" element={<BatchCreatePage />} />
            <Route path="/market" element={<MarketIntelligencePage />} />
            <Route path="/cold-chain" element={<ColdChainPage />} />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/logistics" element={<LogisticsPage />} />
            <Route path="/finance" element={<FinancePage />} />
            <Route path="/traceability" element={<TraceabilityPage />} />
            <Route path="/traceability/:batchCode" element={<TraceabilityPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
};

export default App;
