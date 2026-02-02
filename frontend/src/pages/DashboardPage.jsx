import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Key, Shield, TrendingUp, Plus, Clock, AlertTriangle, CheckCircle } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { PasswordCard } from '@/components/PasswordCard';
import { PasswordModal } from '@/components/PasswordModal';
import { dashboardAPI, passwordsAPI } from '@/lib/api';
import { toast } from 'sonner';
import { useAuth } from '@/lib/auth';

export function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [recentPasswords, setRecentPasswords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editEntry, setEditEntry] = useState(null);

  const fetchData = async () => {
    try {
      const [statsRes, passwordsRes] = await Promise.all([
        dashboardAPI.getStats(),
        passwordsAPI.getAll()
      ]);
      setStats(statsRes.data);
      // Get last 6 passwords
      setRecentPasswords(passwordsRes.data.slice(0, 6));
    } catch (error) {
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleEdit = (entry) => {
    setEditEntry(entry);
    setShowModal(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this password?')) return;
    try {
      await passwordsAPI.delete(id);
      toast.success('Password deleted');
      fetchData();
    } catch (error) {
      toast.error('Failed to delete password');
    }
  };

  const handleModalClose = () => {
    setShowModal(false);
    setEditEntry(null);
  };

  const getSecurityColor = (score) => {
    if (score >= 80) return 'text-green-500';
    if (score >= 50) return 'text-yellow-500';
    return 'text-red-500';
  };

  const formatNextRotation = (dateStr) => {
    if (!dateStr) return 'None scheduled';
    const date = new Date(dateStr);
    const now = new Date();
    const diffDays = Math.ceil((date - now) / (1000 * 60 * 60 * 24));
    if (diffDays < 0) return 'Overdue';
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Tomorrow';
    return `In ${diffDays} days`;
  };

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar onAddPassword={() => setShowModal(true)} />
      
      <main className="flex-1 p-6 lg:p-10 lg:ml-0 ml-0">
        <div className="max-w-6xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-10"
          >
            <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">
              Welcome back, {user?.name?.split(' ')[0] || 'User'}
            </h1>
            <p className="text-muted-foreground">Manage and monitor your password security</p>
          </motion.div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full" />
            </div>
          ) : (
            <>
              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-10">
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1 }}
                  className="bg-card border border-border/50 rounded-xl p-5 hover:border-primary/50 transition-colors"
                  data-testid="total-passwords-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-primary/20 rounded-lg flex items-center justify-center">
                      <Key className="w-6 h-6 text-primary" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Total Passwords</p>
                      <p className="text-2xl font-heading font-bold">{stats?.total_passwords || 0}</p>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 }}
                  className="bg-card border border-border/50 rounded-xl p-5 hover:border-primary/50 transition-colors"
                  data-testid="security-score-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                      <Shield className={`w-6 h-6 ${getSecurityColor(stats?.security_score || 0)}`} />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Security Score</p>
                      <p className={`text-2xl font-heading font-bold ${getSecurityColor(stats?.security_score || 0)}`}>
                        {stats?.security_score || 0}%
                      </p>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                  className="bg-card border border-border/50 rounded-xl p-5 hover:border-primary/50 transition-colors"
                  data-testid="rotations-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
                      <TrendingUp className="w-6 h-6 text-purple-500" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Rotated This Month</p>
                      <p className="text-2xl font-heading font-bold">{stats?.passwords_rotated_this_month || 0}</p>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.4 }}
                  className="bg-card border border-border/50 rounded-xl p-5 hover:border-primary/50 transition-colors"
                  data-testid="next-rotation-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-orange-500/20 rounded-lg flex items-center justify-center">
                      <Clock className="w-6 h-6 text-orange-500" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Next Rotation</p>
                      <p className="text-xl font-heading font-bold">{formatNextRotation(stats?.next_rotation_date)}</p>
                    </div>
                  </div>
                </motion.div>
              </div>

              {/* Alerts */}
              {(stats?.failed_rotations > 0 || stats?.pending_rotations > 0) && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.5 }}
                  className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10"
                >
                  {stats?.failed_rotations > 0 && (
                    <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-5 flex items-center gap-4">
                      <AlertTriangle className="w-8 h-8 text-red-500" />
                      <div>
                        <p className="font-medium text-red-400">Action Required</p>
                        <p className="text-sm text-muted-foreground">
                          {stats.failed_rotations} password(s) need manual rotation
                        </p>
                      </div>
                    </div>
                  )}
                  {stats?.pending_rotations > 0 && (
                    <div className="bg-primary/10 border border-primary/20 rounded-xl p-5 flex items-center gap-4">
                      <CheckCircle className="w-8 h-8 text-primary" />
                      <div>
                        <p className="font-medium text-primary">Auto-Rotation Active</p>
                        <p className="text-sm text-muted-foreground">
                          {stats.pending_rotations} password(s) scheduled for rotation
                        </p>
                      </div>
                    </div>
                  )}
                </motion.div>
              )}

              {/* Recent Passwords */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.6 }}
              >
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-heading font-semibold">Recent Passwords</h2>
                  <motion.button
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => setShowModal(true)}
                    className="bg-primary text-primary-foreground py-2 px-4 rounded-lg font-medium flex items-center gap-2 glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow"
                    data-testid="add-password-btn"
                  >
                    <Plus className="w-5 h-5" />
                    Add Password
                  </motion.button>
                </div>

                {recentPasswords.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {recentPasswords.map((entry) => (
                      <PasswordCard
                        key={entry.id}
                        entry={entry}
                        onEdit={handleEdit}
                        onDelete={handleDelete}
                      />
                    ))}
                  </div>
                ) : (
                  <div className="bg-card border border-border/50 rounded-xl p-12 text-center">
                    <Key className="w-16 h-16 mx-auto mb-4 text-muted-foreground/30" />
                    <h3 className="text-xl font-heading font-semibold mb-2">No passwords yet</h3>
                    <p className="text-muted-foreground mb-6">Start adding passwords to your vault</p>
                    <motion.button
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setShowModal(true)}
                      className="bg-primary text-primary-foreground py-3 px-6 rounded-lg font-medium inline-flex items-center gap-2 glow-primary"
                      data-testid="add-first-password-btn"
                    >
                      <Plus className="w-5 h-5" />
                      Add Your First Password
                    </motion.button>
                  </div>
                )}
              </motion.div>
            </>
          )}
        </div>
      </main>

      <PasswordModal
        isOpen={showModal}
        onClose={handleModalClose}
        onSuccess={fetchData}
        editEntry={editEntry}
      />
    </div>
  );
}
