import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Sprout,
  TrendingUp,
  ThermometerSnowflake,
  ShoppingBag,
  Truck,
  Landmark,
  QrCode,
  LayoutDashboard,
  PlusCircle,
  LogOut,
} from 'lucide-react';

interface Props {
  userEmail: string | null;
  userRole: string | null;
  onLogout: () => void;
}

const NAV_ITEMS = [
  { to: '/', label: 'Farmer Decision', icon: Sprout },
  { to: '/batches/new', label: 'Create Batch', icon: PlusCircle },
  { to: '/market', label: 'Market Intel', icon: TrendingUp },
  { to: '/cold-chain', label: 'Cold Chain IoT', icon: ThermometerSnowflake },
  { to: '/marketplace', label: 'Marketplace', icon: ShoppingBag },
  { to: '/logistics', label: 'Logistics', icon: Truck },
  { to: '/finance', label: 'Micro-Finance', icon: Landmark },
  { to: '/traceability', label: 'QR Traceability', icon: QrCode },
  { to: '/admin', label: 'Admin Analytics', icon: LayoutDashboard },
];

export const Navbar: React.FC<Props> = ({ userEmail, userRole, onLogout }) => {
  return (
    <aside className="sidebar">
      <div>
        <div className="brand">🌾 AgriLink</div>
        <div className="brand-sub">AI • IoT • Blockchain Supply Chain</div>
      </div>
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
        >
          <Icon size={17} />
          <span>{label}</span>
        </NavLink>
      ))}
      <div style={{ marginTop: 'auto', paddingTop: 16, borderTop: '1px solid #1e3f2b' }}>
        {userEmail ? (
          <div style={{ fontSize: '0.78rem', color: '#a7cbb5' }}>
            <div>{userEmail}</div>
            <div style={{ textTransform: 'uppercase', fontWeight: 700, marginBottom: 8 }}>{userRole}</div>
            <button className="btn btn-secondary" style={{ width: '100%', padding: '7px 10px' }} onClick={onLogout}>
              <LogOut size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
              Sign Out
            </button>
          </div>
        ) : (
          <NavLink to="/login" className="nav-link">
            Sign In / Register
          </NavLink>
        )}
      </div>
    </aside>
  );
};
