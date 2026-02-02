import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Eye, EyeOff, Wand2, Globe, Clock, RotateCcw, CheckCircle, AlertTriangle } from 'lucide-react';
import { PasswordGenerator } from './PasswordGenerator';
import { passwordsAPI, foldersAPI } from '@/lib/api';
import { toast } from 'sonner';

export function PasswordModal({ isOpen, onClose, onSuccess, editEntry = null }) {
  const [showPassword, setShowPassword] = useState(false);
  const [showGenerator, setShowGenerator] = useState(false);
  const [loading, setLoading] = useState(false);
  const [folders, setFolders] = useState([]);
  const [formData, setFormData] = useState({
    title: '',
    url: '',
    username: '',
    password: '',
    folder_id: null,
    rotation_days: null,
    notes: '',
    auto_rotate: true,
  });

  useEffect(() => {
    if (isOpen) {
      loadFolders();
    }
  }, [isOpen]);

  useEffect(() => {
    if (editEntry) {
      setFormData({
        title: editEntry.title,
        url: editEntry.url || '',
        username: editEntry.username,
        password: editEntry.password || '',
        folder_id: editEntry.folder_id || null,
        rotation_days: editEntry.rotation_days,
        notes: editEntry.notes || '',
        auto_rotate: editEntry.auto_rotate,
      });
    } else {
      setFormData({
        title: '',
        url: '',
        username: '',
        password: '',
        folder_id: null,
        rotation_days: null,
        notes: '',
        auto_rotate: true,
      });
    }
  }, [editEntry, isOpen]);

  const loadFolders = async () => {
    try {
      const response = await foldersAPI.getAll();
      setFolders(response.data);
    } catch (error) {
      console.error('Failed to load folders:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.username || !formData.url) {
      toast.error('Please fill in title, URL, and username');
      return;
    }

    if (!editEntry && !formData.password) {
      toast.error('Please enter a password');
      return;
    }

    setLoading(true);
    try {
      const payload = {
        title: formData.title,
        url: formData.url,
        username: formData.username,
        folder_id: formData.folder_id,
        rotation_days: formData.rotation_days,
        notes: formData.notes,
        auto_rotate: formData.auto_rotate,
      };

      if (formData.password) {
        payload.password = formData.password;
      }

      if (editEntry) {
        await passwordsAPI.update(editEntry.id, payload);
        toast.success('Password updated!');
      } else {
        await passwordsAPI.create(payload);
        toast.success('Password added!');
      }
      onSuccess();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save password');
    } finally {
      setLoading(false);
    }
  };

  const handleGeneratedPassword = (password) => {
    setFormData({ ...formData, password });
    setShowGenerator(false);
  };

  const handleFolderChange = (folderId) => {
    const folder = folders.find(f => f.id === folderId);
    setFormData({
      ...formData,
      folder_id: folderId || null,
      rotation_days: folder ? folder.rotation_days : formData.rotation_days,
    });
  };

  const isSiteSupported = (url) => {
    if (!url) return false;
    const supportedDomains = ['google.com', 'gmail.com', 'facebook.com', 'twitter.com', 'x.com',
      'instagram.com', 'linkedin.com', 'github.com', 'amazon.com', 'netflix.com', 'spotify.com', 'dropbox.com'];
    const domain = url.toLowerCase().replace(/^https?:\/\//, '').replace('www.', '').split('/')[0];
    return supportedDomains.some(d => domain.includes(d));
  };

  const supported = isSiteSupported(formData.url);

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
          className="relative w-full max-w-lg bg-card border border-border/50 rounded-xl shadow-2xl max-h-[90vh] overflow-y-auto"
          data-testid="password-modal"
        >
          <div className="flex items-center justify-between p-6 border-b border-border/50">
            <h2 className="text-xl font-heading font-semibold">
              {editEntry ? 'Edit Password' : 'Add New Password'}
            </h2>
            <button onClick={onClose} className="p-2 hover:bg-white/5 rounded-lg transition-colors" data-testid="close-modal-btn">
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="p-6 space-y-4">
            {/* Title */}
            <div>
              <label className="block text-sm font-medium mb-2">Title *</label>
              <input
                type="text"
                value={formData.title}
                onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                placeholder="e.g., Gmail Account"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="password-title-input"
              />
            </div>

            {/* URL */}
            <div>
              <label className="block text-sm font-medium mb-2 flex items-center gap-2">
                <Globe className="w-4 h-4 text-primary" />
                Website URL *
              </label>
              <input
                type="text"
                value={formData.url}
                onChange={(e) => setFormData({ ...formData, url: e.target.value })}
                placeholder="https://example.com"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="password-url-input"
              />
              {formData.url && (
                <div className={`mt-2 flex items-center gap-2 text-sm ${supported ? 'text-green-500' : 'text-yellow-500'}`}>
                  {supported ? (
                    <>
                      <CheckCircle className="w-4 h-4" />
                      <span>Auto-rotation supported for this site</span>
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="w-4 h-4" />
                      <span>Manual rotation required for this site</span>
                    </>
                  )}
                </div>
              )}
            </div>

            {/* Username */}
            <div>
              <label className="block text-sm font-medium mb-2">Username / Email *</label>
              <input
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                placeholder="e.g., john@gmail.com"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="password-username-input"
              />
            </div>

            {/* Password */}
            <div>
              <label className="block text-sm font-medium mb-2">
                Password {editEntry ? '(leave empty to keep current)' : '*'}
              </label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  placeholder={editEntry ? 'Enter new password or leave empty' : 'Enter password'}
                  className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 pr-24 font-mono focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                  data-testid="password-password-input"
                />
                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex">
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="p-2 hover:bg-white/10 rounded transition-colors"
                    data-testid="toggle-password-visibility"
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowGenerator(!showGenerator)}
                    className="p-2 hover:bg-white/10 rounded transition-colors text-primary"
                    data-testid="open-generator-btn"
                  >
                    <Wand2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>

            {/* Generator */}
            <AnimatePresence>
              {showGenerator && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="bg-secondary/30 rounded-lg p-4 border border-border/50"
                >
                  <PasswordGenerator onSelect={handleGeneratedPassword} compact />
                </motion.div>
              )}
            </AnimatePresence>

            {/* Folder */}
            <div>
              <label className="block text-sm font-medium mb-2">Folder</label>
              <select
                value={formData.folder_id || ''}
                onChange={(e) => handleFolderChange(e.target.value || null)}
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="password-folder-select"
              >
                <option value="">No folder</option>
                {folders.map((folder) => (
                  <option key={folder.id} value={folder.id}>
                    {folder.name} ({folder.rotation_days} days rotation)
                  </option>
                ))}
              </select>
            </div>

            {/* Auto Rotation */}
            <div className="p-4 bg-secondary/30 rounded-lg border border-border/50">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.auto_rotate}
                  onChange={(e) => setFormData({ ...formData, auto_rotate: e.target.checked })}
                  className="w-5 h-5 accent-primary rounded"
                  data-testid="auto-rotate-checkbox"
                />
                <div>
                  <div className="flex items-center gap-2 font-medium">
                    <RotateCcw className="w-4 h-4 text-primary" />
                    Auto-Rotate Password
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {supported 
                      ? `Automatically change this password every ${formData.rotation_days || 30} days`
                      : 'You will be reminded to change this password manually'
                    }
                  </p>
                </div>
              </label>
            </div>

            {/* Custom Rotation */}
            {formData.auto_rotate && (
              <div>
                <label className="block text-sm font-medium mb-2 flex items-center gap-2">
                  <Clock className="w-4 h-4 text-primary" />
                  Custom Rotation Period (days)
                </label>
                <input
                  type="number"
                  value={formData.rotation_days || ''}
                  onChange={(e) => setFormData({ ...formData, rotation_days: e.target.value ? parseInt(e.target.value) : null })}
                  placeholder="30"
                  min="1"
                  max="365"
                  className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                  data-testid="custom-rotation-input"
                />
              </div>
            )}

            {/* Notes */}
            <div>
              <label className="block text-sm font-medium mb-2">Notes</label>
              <textarea
                value={formData.notes}
                onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                placeholder="Additional notes..."
                rows={2}
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors resize-none"
                data-testid="password-notes-input"
              />
            </div>

            {/* Actions */}
            <div className="flex gap-3 pt-4">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 py-3 px-4 border border-border rounded-lg hover:bg-white/5 transition-colors"
                data-testid="cancel-btn"
              >
                Cancel
              </button>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                type="submit"
                disabled={loading}
                className="flex-1 bg-primary text-primary-foreground py-3 px-4 rounded-lg font-medium glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow disabled:opacity-50"
                data-testid="save-password-btn"
              >
                {loading ? 'Saving...' : editEntry ? 'Update' : 'Add Password'}
              </motion.button>
            </div>
          </form>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
