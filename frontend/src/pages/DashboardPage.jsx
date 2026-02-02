import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Key, Shield, TrendingUp, Plus } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { PasswordCard } from '@/components/PasswordCard';
import { PasswordModal } from '@/components/PasswordModal';
import { dashboardAPI, passwordsAPI } from '@/lib/api';
import { toast } from 'sonner';

export function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editEntry, setEditEntry] = useState(null);

  const fetchStats = async () => {
    try {
      const response = await dashboardAPI.getStats();
      setStats(response.data);
    } catch (error) {
      toast.error('Failed to load dashboard stats');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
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
      fetchStats();
    } catch (error) {
      toast.error('Failed to delete password');
    }
  };

  const handleModalClose = () => {
    setShowModal(false);
    setEditEntry(null);
  };

  const totalPasswords = stats ? stats.total_passwords : 0;
  const securityScore = stats ? stats.security_score : 0;
  const categories = stats ? stats.categories : [];
  const recentEntries = stats ? stats.recent_entries : [];

  const getSecurityColor = () => {
    if (securityScore >= 80) return 'text-green-500';
    if (securityScore >= 50) return 'text-yellow-500';
    return 'text-red-500';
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
            <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">Dashboard</h1>
            <p className="text-muted-foreground">Manage and monitor your password security</p>
          </motion.div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full" />
            </div>
          ) : (
            <>
              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-10">
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.1 }}
                  className="bg-card border border-border/50 rounded-xl p-6 hover:border-primary/50 transition-colors"
                  data-testid="total-passwords-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-primary/20 rounded-lg flex items-center justify-center">
                      <Key className="w-6 h-6 text-primary" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Total Passwords</p>
                      <p className="text-3xl font-heading font-bold">{totalPasswords}</p>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.2 }}
                  className="bg-card border border-border/50 rounded-xl p-6 hover:border-primary/50 transition-colors"
                  data-testid="security-score-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                      <Shield className={`w-6 h-6 ${getSecurityColor()}`} />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Security Score</p>
                      <p className={`text-3xl font-heading font-bold ${getSecurityColor()}`}>
                        {securityScore}%
                      </p>
                    </div>
                  </div>
                </motion.div>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 }}
                  className="bg-card border border-border/50 rounded-xl p-6 hover:border-primary/50 transition-colors"
                  data-testid="categories-stat"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
                      <TrendingUp className="w-6 h-6 text-purple-500" />
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Categories</p>
                      <p className="text-3xl font-heading font-bold">{categories.length}</p>
                    </div>
                  </div>
                </motion.div>
              </div>

              {/* Categories Distribution */}
              {categories.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.4 }}
                  className="bg-card border border-border/50 rounded-xl p-6 mb-10"
                >
                  <h2 className="text-xl font-heading font-semibold mb-4">Categories Distribution</h2>
                  <div className="space-y-3">
                    {categories.map((cat) => {
                      const percentage = totalPasswords > 0 ? (cat.count / totalPasswords) * 100 : 0;
                      return (
                        <div key={cat.category} className="flex items-center gap-4">
                          <span className="w-24 text-sm text-muted-foreground capitalize">{cat.category}</span>
                          <div className="flex-1 bg-secondary/50 rounded-full h-2 overflow-hidden">
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${percentage}%` }}
                              transition={{ duration: 0.5, delay: 0.5 }}
                              className="h-full bg-primary rounded-full"
                            />
                          </div>
                          <span className="w-8 text-sm text-muted-foreground text-right">{cat.count}</span>
                        </div>
                      );
                    })}
                  </div>
                </motion.div>
              )}

              {/* Recent Entries */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 }}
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

                {recentEntries.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {recentEntries.map((entry) => (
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
        onSuccess={fetchStats}
        editEntry={editEntry}
      />
    </div>
  );
}
