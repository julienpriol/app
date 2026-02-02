import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { History, CheckCircle, XCircle, AlertTriangle, Play, TestTube } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { RotationTestModal } from '@/components/RotationTestModal';
import { rotationAPI } from '@/lib/api';
import { toast } from 'sonner';

const statusConfig = {
  success: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-500/10', label: 'Success' },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-500/10', label: 'Failed' },
  manual_required: { icon: AlertTriangle, color: 'text-yellow-500', bg: 'bg-yellow-500/10', label: 'Manual Required' },
  test_dry_run: { icon: TestTube, color: 'text-blue-500', bg: 'bg-blue-500/10', label: 'Test (Dry Run)' },
  test_full: { icon: Play, color: 'text-purple-500', bg: 'bg-purple-500/10', label: 'Test (Full)' }
};

function LogItem({ log, index }) {
  let config = statusConfig[log.status] || statusConfig.failed;
  if (log.method === 'test_dry_run') config = statusConfig.test_dry_run;
  if (log.method === 'test_full') config = statusConfig.test_full;
  const StatusIcon = config.icon;
  
  const formatDate = (isoString) => new Date(isoString).toLocaleString();

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.03 }}
      className="bg-card border border-border/50 rounded-lg p-4 hover:border-primary/30 transition-colors"
      data-testid={`log-${log.id}`}
    >
      <div className="flex items-start gap-4">
        <div className={`p-2 rounded-lg ${config.bg}`}>
          <StatusIcon className={`w-5 h-5 ${config.color}`} />
        </div>
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-1">
            <span className={`text-sm font-medium ${config.color}`}>{config.label}</span>
            <span className="text-xs text-muted-foreground">{formatDate(log.timestamp)}</span>
          </div>
          
          <p className="text-sm text-muted-foreground mb-2">{log.message}</p>
          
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

  const handleCloseModal = () => {
    setShowTestModal(false);
    fetchLogs();
  };

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      <RotationTestModal isOpen={showTestModal} onClose={handleCloseModal} />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-4xl mx-auto">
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

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="flex gap-2 mb-6 flex-wrap"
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
              {filteredLogs.map((log, i) => (
                <LogItem key={log.id} log={log} index={i} />
              ))}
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
