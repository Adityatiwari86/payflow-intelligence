import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';

const ICONS: Record<string, React.ReactNode> = {
  dashboard: <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l9-9 9 9M5 10v10a1 1 0 001 1h4v-6h4v6h4a1 1 0 001-1V10" />,
  search: <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />,
  cart: <path strokeLinecap="round" strokeLinejoin="round" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.3 2.3c-.6.6-.2 1.7.7 1.7H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />,
  payments: <path strokeLinecap="round" strokeLinejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 003-3V8a3 3 0 00-3-3H6a3 3 0 00-3 3v8a3 3 0 003 3z" />,
  finance: <path strokeLinecap="round" strokeLinejoin="round" d="M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6" />,
  recon: <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />,
  invest: <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />,
  reports: <path strokeLinecap="round" strokeLinejoin="round" d="M9 17v-2m3 2v-6m3 6v-4m6 4V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2h14a2 2 0 002-2z" />,
  customers: <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />,
  settings: <path strokeLinecap="round" strokeLinejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z M15 12a3 3 0 11-6 0 3 3 0 016 0z" />,
};

const NavItem: React.FC<{ to: string; icon: string; label: string; end?: boolean }> = ({ to, icon, label, end }) => (
  <NavLink
    to={to}
    end={end}
    className={({ isActive }) =>
      `flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] font-medium transition-all ${
        isActive
          ? 'pf-nav-active text-white'
          : 'text-slate-400 hover:text-white hover:bg-white/[0.04]'
      }`
    }
  >
    <svg className="w-[18px] h-[18px] shrink-0" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
      {ICONS[icon]}
    </svg>
    {label}
  </NavLink>
);

const SectionLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="px-3 pt-4 pb-1 text-[10px] font-semibold uppercase tracking-widest text-slate-600">{children}</div>
);

export const Sidebar: React.FC = () => {
  const navigate = useNavigate();
  return (
    <aside className="w-[210px] shrink-0 h-screen sticky top-0 flex flex-col border-r border-white/[0.08] bg-[#0A1220]">
      {/* Brand - spec §2 */}
      <div className="px-5 pt-6 pb-4 flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl flex items-center justify-center text-white font-bold text-sm"
             style={{ background: 'linear-gradient(135deg,#8B5CF6,#7C3AED)', boxShadow: '0 0 14px rgba(139,92,246,0.45)' }}>
          PF
        </div>
        <div className="leading-tight">
          <div className="text-sm font-bold text-white">PayFlow</div>
          <div className="text-[11px] text-purple-400">Intelligence</div>
        </div>
      </div>

      {/* Nav - spec §7 */}
      <nav className="flex-1 overflow-y-auto px-3 pb-2">
        <NavItem to="/dashboard" icon="dashboard" label="Dashboard" />
        <SectionLabel>Commerce</SectionLabel>
        <NavItem to="/commerce" icon="search" label="AI Search" />
        <NavItem to="/cart" icon="cart" label="Cart" />
        <SectionLabel>Operations</SectionLabel>
        <NavItem to="/payments" icon="payments" label="Payments" />
        <NavItem to="/finance" icon="finance" label="Finance" />
        <NavItem to="/reconciliation" icon="recon" label="Reconciliation" />
        <NavItem to="/investigations" icon="invest" label="Investigations" />
        <SectionLabel>Manage</SectionLabel>
        <NavItem to="/reports" icon="reports" label="Reports" />
        <NavItem to="/customers" icon="customers" label="Customers" />
        <NavItem to="/settings" icon="settings" label="Settings" />
      </nav>

      {/* AI Finance Assistant - spec §8 */}
      <div className="p-3">
        <div className="pf-card p-4" style={{ boxShadow: '0 0 20px rgba(139,92,246,0.12)' }}>
          <div className="flex items-center gap-2 mb-2">
            <span className="w-6 h-6 rounded-lg bg-purple-600/30 flex items-center justify-center text-purple-300 text-xs">✦</span>
            <span className="text-[12px] font-semibold text-white">AI Finance Assistant</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-snug mb-3">
            Ask me to analyze payments, settlements, discrepancies…
          </p>
          <button className="pf-btn-primary w-full text-xs py-2" onClick={() => navigate('/investigations')}>
            Ask Now →
          </button>
        </div>
      </div>
    </aside>
  );
};

export const TopHeader: React.FC = () => {
  const navigate = useNavigate();
  return (
    <header className="sticky top-0 z-20 flex items-center gap-4 px-6 py-3 border-b border-white/[0.08] bg-[#0A1220]/85 backdrop-blur">
      <div className="flex-1 max-w-xl">
        <input
          className="w-full bg-[#131D2D] border border-white/[0.08] rounded-full px-5 py-2.5 text-sm text-slate-200 placeholder-slate-500 outline-none focus:border-purple-500/60"
          placeholder='Ask anything… (e.g., "I need headphones under ₹5,000 for gaming")'
          onKeyDown={e => {
            if (e.key === 'Enter') navigate('/commerce?' + encodeURIComponent((e.target as HTMLInputElement).value));
          }}
        />
      </div>
      <div className="flex-1" />
      <button className="w-9 h-9 rounded-full bg-[#131D2D] border border-white/[0.08] text-slate-300 text-sm" title="Notifications">🔔</button>
      <button className="w-9 h-9 rounded-full bg-[#131D2D] border border-white/[0.08] text-slate-300 text-sm" title="Theme">◐</button>
      <div className="flex items-center gap-2 pl-2">
        <div className="w-9 h-9 rounded-full bg-gradient-to-br from-purple-500 to-blue-500 flex items-center justify-center text-xs font-bold text-white">AD</div>
        <div className="leading-tight hidden sm:block">
          <div className="text-[13px] font-semibold text-white">Admin User</div>
          <div className="text-[11px] text-slate-500">Finance Admin</div>
        </div>
      </div>
    </header>
  );
};

const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="flex min-h-screen" style={{ background: 'var(--pf-bg)' }}>
      <Sidebar />
      <div className="flex-1 min-w-0">
        <TopHeader />
        <main className="p-6">{children}</main>
      </div>
    </div>
  );
};

export default AppShell;
