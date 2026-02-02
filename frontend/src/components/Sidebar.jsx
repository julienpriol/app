import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Shield, Key, Home, Settings, LogOut, Menu, X, Plus, Folder, Wand2, History } from 'lucide-react';
import { useAuth } from '@/lib/auth';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: Home },
  { path: '/vault', label: 'Vault', icon: Key },
  { path: '/folders', label: 'Folders', icon: Folder },
  { path: '/generator', label: 'Generator', icon: Wand2 },
  { path: '/logs', label: 'Rotation Logs', icon: History },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar({ onAddPassword }) {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const SidebarContent = () => (
    <>
      {/* Logo */}
      <div className="p-6 border-b border-border/50">
        <Link to="/dashboard" className="flex items-center gap-3">
          <div className="w-10 h-10 bg-primary/20 rounded-lg flex items-center justify-center">
            <Shield className="w-6 h-6 text-primary" />
          </div>
          {!isCollapsed && (
            <span className="font-heading font-bold text-xl">LockInPass</span>
          )}
        </Link>
      </div>

      {/* Add Password Button */}
      {onAddPassword && (
        <div className="p-4">
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => {
              onAddPassword?.();
              setIsMobileOpen(false);
            }}
            className={`w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium flex items-center justify-center gap-2 glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow ${
              isCollapsed ? 'px-3' : 'px-4'
            }`}
            data-testid="add-password-sidebar-btn"
          >
            <Plus className="w-5 h-5" />
            {!isCollapsed && <span>Add Password</span>}
          </motion.button>
        </div>
      )}

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-2">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          const Icon = item.icon;
          return (
            <Link
              key={item.path}
              to={item.path}
              onClick={() => setIsMobileOpen(false)}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                isActive
                  ? 'bg-primary/10 text-primary border border-primary/20'
                  : 'hover:bg-white/5 text-muted-foreground hover:text-foreground'
              }`}
              data-testid={`nav-${item.path.slice(1)}`}
            >
              <Icon className="w-5 h-5" />
              {!isCollapsed && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* User Section */}
      <div className="p-4 border-t border-border/50">
        <div className={`flex items-center gap-3 ${isCollapsed ? 'justify-center' : ''}`}>
          <div className="w-10 h-10 bg-secondary rounded-full flex items-center justify-center">
            <span className="font-medium">{user?.name?.[0]?.toUpperCase() || 'U'}</span>
          </div>
          {!isCollapsed && (
            <div className="flex-1 min-w-0">
              <p className="font-medium truncate">{user?.name}</p>
              <p className="text-sm text-muted-foreground truncate">{user?.email}</p>
            </div>
          )}
        </div>
        <button
          onClick={handleLogout}
          className={`w-full mt-4 flex items-center gap-3 px-4 py-3 rounded-lg text-muted-foreground hover:text-red-400 hover:bg-red-500/10 transition-colors ${
            isCollapsed ? 'justify-center' : ''
          }`}
          data-testid="logout-btn"
        >
          <LogOut className="w-5 h-5" />
          {!isCollapsed && <span>Logout</span>}
        </button>
      </div>
    </>
  );

  return (
    <>
      {/* Mobile Menu Button */}
      <button
        onClick={() => setIsMobileOpen(!isMobileOpen)}
        className="lg:hidden fixed top-4 left-4 z-50 p-2 bg-card border border-border rounded-lg"
        data-testid="mobile-menu-btn"
      >
        {isMobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
      </button>

      {/* Mobile Sidebar */}
      {isMobileOpen && (
        <div
          className="lg:hidden fixed inset-0 bg-black/50 z-40"
          onClick={() => setIsMobileOpen(false)}
        />
      )}
      <aside
        className={`lg:hidden fixed left-0 top-0 h-full w-64 bg-card/95 backdrop-blur-xl border-r border-border/50 z-40 transform transition-transform ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full'
        } flex flex-col`}
      >
        <SidebarContent />
      </aside>

      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col bg-card/50 backdrop-blur-xl border-r border-border/50 h-screen sticky top-0 transition-all ${
          isCollapsed ? 'w-20' : 'w-64'
        }`}
      >
        <SidebarContent />
        
        {/* Collapse Button */}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="absolute -right-3 top-20 w-6 h-6 bg-card border border-border rounded-full flex items-center justify-center hover:bg-secondary transition-colors"
          data-testid="collapse-sidebar-btn"
        >
          <span className={`text-xs transition-transform ${isCollapsed ? 'rotate-180' : ''}`}>‹</span>
        </button>
      </aside>
    </>
  );
}
