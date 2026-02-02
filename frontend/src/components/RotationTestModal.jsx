import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle, XCircle, Play, TestTube, Image, X } from 'lucide-react';
import { rotationAPI } from '@/lib/api';
import { toast } from 'sonner';

export function RotationTestModal({ isOpen, onClose }) {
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

  const renderForm = () => (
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
          <span className="flex items-center gap-2">
            <span className="animate-spin w-5 h-5 border-2 border-white border-t-transparent rounded-full" />
            Testing... (may take 30-60s)
          </span>
        ) : (
          <span className="flex items-center gap-2">
            <Play className="w-5 h-5" />
            Run Test
          </span>
        )}
      </button>
    </form>
  );

  const renderResult = () => {
    if (!result) return null;
    
    return (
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
    );
  };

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

          {renderForm()}
          {renderResult()}
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
