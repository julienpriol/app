import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { History, CheckCircle, XCircle, AlertTriangle, Play, TestTube, Image, X } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { rotationAPI } from '@/lib/api';
import { toast } from 'sonner';

const statusConfig = {
  success: {
    icon: CheckCircle,
    color: 'text-green-500',
    bg: 'bg-green-500/10',
    label: 'Success'
  },
  failed: {
    icon: XCircle,
    color: 'text-red-500',
    bg: 'bg-red-500/10',
    label: 'Failed'
  },
  manual_required: {
    icon: AlertTriangle,
    color: 'text-yellow-500',
    bg: 'bg-yellow-500/10',
    label: 'Manual Required'
  },
  test_dry_run: {
    icon: TestTube,
    color: 'text-blue-500',
    bg: 'bg-blue-500/10',
    label: 'Test (Dry Run)'
  },
  test_full: {
    icon: Play,
    color: 'text-purple-500',
    bg: 'bg-purple-500/10',
    label: 'Test (Full)'
  }
};

function RotationTestModal({ isOpen, onClose }) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [formData, setFormData] = useState({
    url: 'https://github.com',
    username: '',
    password: '',
    dry_run: true
  });

  const handleTest = async (e) => {
    e.preventDefault();
    if (!formData.url || !formData.username || !formData.password) {
      toast.error('Please fill in all fields');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const response = await rotationAPI.testRotation(formData);
      setResult(response.data);
      if (response.data.success) {
        toast.success('Test successful!');
      } else {
        toast.error('Test failed');
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Test failed');
      setResult({ success: false, message: error.message, screenshots: [] });
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="absolute inset-0 bg-black/80 backdrop-blur-sm"
        />

        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          className="relative w-full max-w-2xl bg-card border border-border/50 rounded-xl shadow-2xl max-h-[90vh] overflow-y-auto"
        >
          <div className="flex items-center justify-between p-6 border-b border-border/50">
            <h2 className="text-xl font-heading font-semibold flex items-center gap-2">
              <TestTube className="w-5 h-5 text-primary" />
              Test Password Rotation
            </h2>
            <button onClick={onClose} className="p-2 hover:bg-white/5 rounded-lg transition-colors">
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleTest} className="p-6 space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Website URL</label>
              <select
                value={formData.url}
                onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary"
              >
                <option value="https://github.com">GitHub</option>
                <option value="https://gmail.com">Google/Gmail</option>
                <option value="https://facebook.com">Facebook</option>
                <option value="https://twitter.com">Twitter/X</option>
                <option value="https://linkedin.com">LinkedIn</option>
                <option value="https://instagram.com">Instagram</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Username/Email</label>
              <input
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                placeholder="Your username or email for this site"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Current Password</label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                placeholder="Your current password"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary"
              />
            </div>

            <div className="p-4 bg-secondary/30 rounded-lg">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.dry_run}
                  onChange={(e) => setFormData({ ...formData, dry_run: e.target.checked })}
                  className="w-5 h-5 accent-primary rounded"
                />
                <div>
                  <div className="font-medium">Dry Run Mode</div>
                  <p className="text-xs text-muted-foreground">
                    Test login only - will NOT change your password
                  </p>
                </div>
              </label>
            </div>

            {!formData.dry_run && (
              <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm">
                <strong>Warning:</strong> This will actually change your password on the selected site!
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-primary text-primary-foreground py-3 px-4 rounded-lg font-medium hover:bg-primary/90 disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="animate-spin w-5 h-5 border-2 border-white border-t-transparent rounded-full" />
                  Testing... (may take 30-60s)
                </>
              ) : (
                <>
                  <Play className="w-5 h-5" />
                  Run Test
                </>
              )}
            </button>
          </form>

          {result && (
            <div className="p-6 border-t border-border/50">
              <h3 className="font-medium mb-3 flex items-center gap-2">
                {result.success ? (
                  <CheckCircle className="w-5 h-5 text-green-500" />
                ) : (
                  <XCircle className="w-5 h-5 text-red-500" />
                )}
                Result: {result.success ? 'Success' : 'Failed'}
              </h3>
              <p className="text-sm text-muted-foreground mb-4">{result.message}</p>

              {result.screenshots && result.screenshots.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium mb-2 flex items-center gap-2">
                    <Image className="w-4 h-4" />
                    Screenshots ({result.screenshots.length})
                  </h4>
                  <div className="grid grid-cols-2 gap-2">
                    {result.screenshots.map((filename, i) => (
                      <a
                        key={i}
                        href={rotationAPI.getScreenshot(filename)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs text-primary hover:underline bg-secondary/50 p-2 rounded"
                      >
                        {filename}
                      </a>
                    ))}
                  </div>
                </div>
              )}

              {result.new_password && (
                <div className="mt-4 p-3 bg-green-500/10 border border-green-500/30 rounded-lg">
                  <p className="text-sm text-green-400">
                    New password: <code className="bg-black/20 px-2 py-1 rounded">{result.new_password}</code>
                  </p>
                </div>
              )}
            </div>
          )}
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

export function RotationLogsPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [showTestModal, setShowTestModal] = useState(false);

  const fetchLogs = async () => {
    try {
      const response = await rotationAPI.getAllLogs();
      setLogs(response.data);
    } catch (error) {
      toast.error('Failed to load rotation logs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const filteredLogs = filter === 'all' 
    ? logs 
    : logs.filter(log => log.status === filter || log.method === filter);

  const formatDate = (isoString) => {
    const date = new Date(isoString);
    return date.toLocaleString();
  };

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      <RotationTestModal isOpen={showTestModal} onClose={() => { setShowTestModal(false); fetchLogs(); }} />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-10 flex items-start justify-between"
          >
            <div>
              <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2 flex items-center gap-3">
                <History className="w-8 h-8 text-primary" />
                Rotation Logs
              </h1>
              <p className="text-muted-foreground">History of all password rotation attempts</p>
            </div>
            <button
              onClick={() => setShowTestModal(true)}
              className="flex items-center gap-2 bg-primary/20 border border-primary text-primary px-4 py-2 rounded-lg hover:bg-primary/30 transition-colors"
              data-testid="test-rotation-btn"
            >
              <TestTube className="w-4 h-4" />
              Test Rotation
            </button>
          </motion.div>

          {/* Filters */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="flex gap-2 mb-6"
          >
            {['all', 'success', 'failed', 'manual_required'].map((status) => (
              <button
                key={status}
                onClick={() => setFilter(status)}
                className={`px-4 py-2 rounded-lg text-sm transition-colors ${
                  filter === status
                    ? 'bg-primary/20 border border-primary text-primary'
                    : 'bg-card border border-border hover:border-primary/50'
                }`}
                data-testid={`filter-${status}`}
              >
                {status === 'all' ? 'All' : statusConfig[status]?.label || status}
              </button>
            ))}
          </motion.div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full" />
            </div>
          ) : filteredLogs.length > 0 ? (
            <div className="space-y-3">
              {filteredLogs.map((log, i) => {
                let config = statusConfig[log.status] || statusConfig.failed;
                // Override for test methods
                if (log.method === 'test_dry_run') config = statusConfig.test_dry_run;
                if (log.method === 'test_full') config = statusConfig.test_full;
                const StatusIcon = config.icon;
                
                return (
                  <motion.div
                    key={log.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.03 }}
                    className="bg-card border border-border/50 rounded-lg p-4 hover:border-primary/30 transition-colors"
                    data-testid={`log-${log.id}`}
                  >
                    <div className="flex items-start gap-4">
                      <div className={`p-2 rounded-lg ${config.bg}`}>
                        <StatusIcon className={`w-5 h-5 ${config.color}`} />
                      </div>
                      
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between mb-1">
                          <span className={`text-sm font-medium ${config.color}`}>
                            {config.label}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            {formatDate(log.timestamp)}
                          </span>
                        </div>
                        
                        <p className="text-sm text-muted-foreground mb-2">
                          {log.message}
                        </p>
                        
                        <div className="flex items-center gap-4 text-xs text-muted-foreground">
                          <span>Method: <code className="bg-secondary/50 px-1 rounded">{log.method}</code></span>
                          {log.old_password_hint !== '***' && (
                            <span>Old: <code className="bg-secondary/50 px-1 rounded">{log.old_password_hint}</code></span>
                          )}
                        </div>
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-card border border-border/50 rounded-xl p-12 text-center"
            >
              <History className="w-16 h-16 mx-auto mb-4 text-muted-foreground/30" />
              <h3 className="text-xl font-heading font-semibold mb-2">
                {filter === 'all' ? 'No rotation logs yet' : `No ${filter} logs`}
              </h3>
              <p className="text-muted-foreground">
                {filter === 'all' 
                  ? 'Password rotation history will appear here'
                  : 'Try selecting a different filter'
                }
              </p>
            </motion.div>
          )}
        </div>
      </main>
    </div>
  );
}
