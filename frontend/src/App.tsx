import React from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import './index.css';

import { Home } from './pages/Home';
import { FinanceDashboard } from './pages/FinanceDashboard';
import Dashboard from './pages/Dashboard';
import CommercePage from './pages/CommercePage';
import PaymentsPage from './pages/PaymentsPage';
import ReconciliationPage from './pages/ReconciliationPage';
import InvestigationsPage from './pages/InvestigationsPage';
import { CheckoutView } from './components/checkout/CheckoutView';
import { InvestigationUI } from './components/finance/InvestigationUI';
import { CartSummary } from './components/cart/CartSummary';
import AppShell from './components/layout/AppShell';

const Placeholder: React.FC<{ title: string }> = ({ title }) => (
  <div className="max-w-6xl">
    <h2 className="text-xl font-bold text-white mb-1">{title}</h2>
    <p className="text-sm text-slate-400 mb-6">This section is part of the PayFlow platform roadmap.</p>
    <div className="pf-card p-10 text-center">
      <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-purple-600/10 flex items-center justify-center text-purple-300 text-2xl">✦</div>
      <p className="text-slate-300 font-medium">Coming soon</p>
      <p className="text-slate-500 text-sm mt-1">Core intelligence flows are live — check the Dashboard.</p>
    </div>
  </div>
);

const CartPage: React.FC = () => (
  <div className="max-w-3xl">
    <h2 className="text-xl font-bold text-white mb-6">Your Cart</h2>
    <CartSummary customerId="cust-001" />
  </div>
);

const App = () => {
  return (
    <Router>
      <AppShell>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/commerce" element={<CommercePage />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/payments" element={<PaymentsPage />} />
          <Route path="/finance" element={<FinanceDashboard />} />
          <Route path="/finance/dashboard" element={<FinanceDashboard />} />
          <Route path="/reconciliation" element={<ReconciliationPage />} />
          <Route path="/investigations" element={<InvestigationsPage />} />
          <Route path="/investigation/:settlementId" element={<InvestigationUI />} />
          <Route path="/checkout/:orderId/:paymentId" element={<CheckoutView />} />
          <Route path="/reports" element={<Placeholder title="Reports" />} />
          <Route path="/customers" element={<Placeholder title="Customers" />} />
          <Route path="/settings" element={<Placeholder title="Settings" />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </AppShell>
    </Router>
  );
};

export default App;
