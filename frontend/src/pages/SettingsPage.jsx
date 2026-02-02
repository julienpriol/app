import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { User, Mail, Shield, LogOut, Trash2, Bell, QrCode, Check, Copy } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { useAuth } from '@/lib/auth';
import { authAPI, settingsAPI } from '@/lib/api';
import { toast } from 'sonner';
import { useNavigate } from 'react-router-dom';

export function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [show2FASetup, setShow2FASetup] = useState(false);
  const [setup2FAData, setSetup2FAData] = useState(null);
  const [totpCode, setTotpCode] = useState('');
  const [loading2FA, setLoading2FA] = useState(false);
  const [backupCodesCopied, setBackupCodesCopied] = useState(false);
  
  const [notifications, setNotifications] = useState({
    email_on_rotation_success: true,
    email_on_rotation_failure: true,
    email_on_manual_required: true,
  });

  useEffect(() => {
    loadNotificationSettings();
  }, []);

  const loadNotificationSettings = async () => {
    try {
      const response = await settingsAPI.getNotifications();
      setNotifications(response.data);
    } catch (error) {
      console.error('Failed to load notification settings');
    }
  };

  const handleNotificationChange = async (key, value) => {
    const newSettings = { ...notifications, [key]: value };
    setNotifications(newSettings);
    try {
      await settingsAPI.updateNotifications(newSettings);
      toast.success('Notification settings updated');
    } catch (error) {
      toast.error('Failed to update settings');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const handleSetup2FA = async () => {
    setLoading2FA(true);
    try {
      const response = await authAPI.setup2FA();
      setSetup2FAData(response.data);
      setShow2FASetup(true);
    } catch (error) {
      toast.error('Failed to setup 2FA');
    } finally {
      setLoading2FA(false);
    }
  };

  const handleConfirm2FA = async () => {
    if (totpCode.length < 6) {
      toast.error('Please enter a valid 6-digit code');
      return;
    }

    setLoading2FA(true);
    try {
      await authAPI.confirm2FA(totpCode);
      toast.success('2FA enabled successfully!');
      setShow2FASetup(false);
      setSetup2FAData(null);
      setTotpCode('');
      window.location.reload();
    } catch (error) {
      toast.error('Invalid code');
    } finally {
      setLoading2FA(false);
    }
  };

  const handleDisable2FA = async () => {
    const code = window.prompt('Enter your 2FA code to disable:');
    if (!code) return;

    try {
      await authAPI.disable2FA(code);
      toast.success('2FA disabled');
      window.location.reload();
    } catch (error) {
      toast.error('Invalid code');
    }
  };

  const copyBackupCodes = () => {
    if (setup2FAData && setup2FAData.backup_codes) {
      navigator.clipboard.writeText(setup2FAData.backup_codes.join('\n'));
      setBackupCodesCopied(true);
      toast.success('Backup codes copied!');
      setTimeout(() => setBackupCodesCopied(false), 2000);
    }
  };

  const userName = user ? user.name : '';
  const userEmail = user ? user.email : '';
  const userInitial = userName ? userName[0].toUpperCase() : 'U';
  const has2FA = user ? user.has_2fa : false;

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-2xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-10"
          >
            <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">Settings</h1>
            <p className="text-muted-foreground">Manage your account and security preferences</p>
          </motion.div>

          {/* Profile Section */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="bg-card border border-border/50 rounded-xl p-6 mb-6"
          >
            <h2 className="text-lg font-heading font-semibold mb-6 flex items-center gap-2">
              <User className="w-5 h-5 text-primary" />
              Profile Information
            </h2>
            
            <div className="flex items-center gap-4 p-4 bg-secondary/30 rounded-lg">
              <div className="w-16 h-16 bg-primary/20 rounded-full flex items-center justify-center">
                <span className="text-2xl font-bold text-primary">{userInitial}</span>
              </div>
              <div>
                <p className="font-medium text-lg">{userName}</p>
                <p className="text-muted-foreground flex items-center gap-2">
                  <Mail className="w-4 h-4" />
                  {userEmail}
                </p>
              </div>
            </div>
          </motion.div>

          {/* 2FA Section */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-card border border-border/50 rounded-xl p-6 mb-6"
          >
            <h2 className="text-lg font-heading font-semibold mb-6 flex items-center gap-2">
              <Shield className="w-5 h-5 text-primary" />
              Two-Factor Authentication (2FA)
            </h2>
            
            {has2FA ? (
              <div className="space-y-4">
                <div className="flex items-center gap-3 p-4 bg-green-500/10 border border-green-500/20 rounded-lg">
                  <Check className="w-5 h-5 text-green-500" />
                  <div>
                    <p className="font-medium text-green-400">2FA is enabled</p>
                    <p className="text-sm text-muted-foreground">Your account is protected</p>
                  </div>
                </div>
                <button
                  onClick={handleDisable2FA}
                  className="text-red-400 hover:text-red-300 text-sm hover:underline"
                  data-testid="disable-2fa-btn"
                >
                  Disable 2FA
                </button>
              </div>
            ) : show2FASetup && setup2FAData ? (
              <div className="space-y-6">
                <div className="text-center">
                  <p className="text-sm text-muted-foreground mb-4">
                    Scan this QR code with your authenticator app
                  </p>
                  <img 
                    src={setup2FAData.qr_code} 
                    alt="2FA QR Code" 
                    className="mx-auto w-48 h-48 bg-white rounded-lg p-2"
                  />
                </div>

                <div className="p-4 bg-yellow-500/10 border border-yellow-500/20 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <p className="font-medium text-yellow-400">Backup Codes</p>
                    <button
                      onClick={copyBackupCodes}
                      className="text-xs text-primary hover:underline flex items-center gap-1"
                    >
                      {backupCodesCopied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                      {backupCodesCopied ? 'Copied!' : 'Copy'}
                    </button>
                  </div>
                  <div className="grid grid-cols-2 gap-2 font-mono text-sm">
                    {setup2FAData.backup_codes.map((code, i) => (
                      <div key={i} className="bg-secondary/50 px-2 py-1 rounded text-center">
                        {code}
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium mb-2">Enter code from authenticator</label>
                  <input
                    type="text"
                    value={totpCode}
                    onChange={(e) => setTotpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="000000"
                    maxLength={6}
                    className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 text-center text-xl font-mono tracking-widest focus:border-primary focus:ring-1 focus:ring-primary/50"
                    data-testid="setup-totp-input"
                  />
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => {
                      setShow2FASetup(false);
                      setSetup2FAData(null);
                    }}
                    className="flex-1 py-3 border border-border rounded-lg hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={handleConfirm2FA}
                    disabled={loading2FA || totpCode.length < 6}
                    className="flex-1 bg-primary text-primary-foreground py-3 rounded-lg font-medium disabled:opacity-50"
                    data-testid="confirm-2fa-btn"
                  >
                    {loading2FA ? 'Verifying...' : 'Enable 2FA'}
                  </motion.button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <p className="text-muted-foreground">
                  Add an extra layer of security to your account.
                </p>
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={handleSetup2FA}
                  disabled={loading2FA}
                  className="bg-primary text-primary-foreground py-3 px-6 rounded-lg font-medium flex items-center gap-2 glow-primary disabled:opacity-50"
                  data-testid="setup-2fa-btn"
                >
                  <QrCode className="w-5 h-5" />
                  {loading2FA ? 'Loading...' : 'Setup 2FA'}
                </motion.button>
              </div>
            )}
          </motion.div>

          {/* Notification Settings */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="bg-card border border-border/50 rounded-xl p-6 mb-6"
          >
            <h2 className="text-lg font-heading font-semibold mb-6 flex items-center gap-2">
              <Bell className="w-5 h-5 text-primary" />
              Notification Settings
            </h2>
            
            <div className="space-y-4">
              <NotificationToggle
                label="Password rotation success"
                desc="Get notified when a password is rotated"
                checked={notifications.email_on_rotation_success}
                onChange={(v) => handleNotificationChange('email_on_rotation_success', v)}
              />
              <NotificationToggle
                label="Password rotation failure"
                desc="Get alerted when rotation fails"
                checked={notifications.email_on_rotation_failure}
                onChange={(v) => handleNotificationChange('email_on_rotation_failure', v)}
              />
              <NotificationToggle
                label="Manual intervention required"
                desc="Get notified when manual change is needed"
                checked={notifications.email_on_manual_required}
                onChange={(v) => handleNotificationChange('email_on_manual_required', v)}
              />
            </div>
          </motion.div>

          {/* Danger Zone */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
            className="bg-card border border-red-500/20 rounded-xl p-6"
          >
            <h2 className="text-lg font-heading font-semibold mb-6 text-red-400">Danger Zone</h2>
            
            <div className="space-y-4">
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-3 p-4 bg-secondary/30 rounded-lg hover:bg-secondary/50 transition-colors"
                data-testid="logout-settings-btn"
              >
                <LogOut className="w-5 h-5 text-muted-foreground" />
                <div className="text-left">
                  <p className="font-medium">Sign Out</p>
                  <p className="text-sm text-muted-foreground">Sign out of your account</p>
                </div>
              </button>

              {!showDeleteConfirm ? (
                <button
                  onClick={() => setShowDeleteConfirm(true)}
                  className="w-full flex items-center gap-3 p-4 bg-red-500/10 rounded-lg hover:bg-red-500/20 text-red-400"
                  data-testid="delete-account-btn"
                >
                  <Trash2 className="w-5 h-5" />
                  <div className="text-left">
                    <p className="font-medium">Delete Account</p>
                    <p className="text-sm text-red-400/70">Permanently delete all data</p>
                  </div>
                </button>
              ) : (
                <div className="p-4 bg-red-500/10 rounded-lg border border-red-500/20">
                  <p className="text-red-400 mb-4">This action cannot be undone.</p>
                  <div className="flex gap-3">
                    <button
                      onClick={() => setShowDeleteConfirm(false)}
                      className="flex-1 py-2 border border-border rounded-lg hover:bg-white/5"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => toast.error('Not implemented')}
                      className="flex-1 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </div>
      </main>
    </div>
  );
}

function NotificationToggle({ label, desc, checked, onChange }) {
  return (
    <label className="flex items-center justify-between p-4 bg-secondary/30 rounded-lg cursor-pointer hover:bg-secondary/50 transition-colors">
      <div>
        <p className="font-medium">{label}</p>
        <p className="text-sm text-muted-foreground">{desc}</p>
      </div>
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="w-5 h-5 accent-primary"
      />
    </label>
  );
}
