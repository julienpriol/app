import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Eye, EyeOff, Wand2 } from 'lucide-react';
import { PasswordGenerator } from './PasswordGenerator';
import { passwordsAPI } from '@/lib/api';
import { toast } from 'sonner';

const categories = [
  { value: 'general', label: 'General', icon: '🔑' },
  { value: 'social', label: 'Social', icon: '💬' },
  { value: 'finance', label: 'Finance', icon: '💳' },
  { value: 'work', label: 'Work', icon: '💼' },
  { value: 'shopping', label: 'Shopping', icon: '🛒' },
  { value: 'entertainment', label: 'Entertainment', icon: '🎮' },
];

export function PasswordModal({ isOpen, onClose, onSuccess, editEntry = null }) {
  const [showPassword, setShowPassword] = useState(false);
  const [showGenerator, setShowGenerator] = useState(false);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    username: '',
    password: '',
    website: '',
    category: 'general',
    notes: '',
  });

  useEffect(() => {
    if (editEntry) {
      setFormData({
        title: editEntry.title,
        username: editEntry.username,
        password: editEntry.password,
        website: editEntry.website || '',
        category: editEntry.category,
        notes: editEntry.notes || '',
      });
    } else {
      setFormData({
        title: '',
        username: '',
        password: '',
        website: '',
        category: 'general',
        notes: '',
      });
    }
  }, [editEntry, isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.title || !formData.username || !formData.password) {
      toast.error('Please fill in all required fields');
      return;
    }

    setLoading(true);
    try {
      if (editEntry) {
        await passwordsAPI.update(editEntry.id, formData);
        toast.success('Password updated successfully!');
      } else {
        await passwordsAPI.create(formData);
        toast.success('Password added successfully!');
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

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="absolute inset-0 bg-black/80 backdrop-blur-sm"
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          className="relative w-full max-w-lg bg-card border border-border/50 rounded-xl shadow-2xl max-h-[90vh] overflow-y-auto"
          data-testid="password-modal"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-border/50">
            <h2 className="text-xl font-heading font-semibold">
              {editEntry ? 'Edit Password' : 'Add New Password'}
            </h2>
            <button
              onClick={onClose}
              className="p-2 hover:bg-white/5 rounded-lg transition-colors"
              data-testid="close-modal-btn"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Form */}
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
              <label className="block text-sm font-medium mb-2">Password *</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  placeholder="Enter password"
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

            {/* Website */}
            <div>
              <label className="block text-sm font-medium mb-2">Website URL</label>
              <input
                type="text"
                value={formData.website}
                onChange={(e) => setFormData({ ...formData, website: e.target.value })}
                placeholder="e.g., https://gmail.com"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="password-website-input"
              />
            </div>

            {/* Category */}
            <div>
              <label className="block text-sm font-medium mb-2">Category</label>
              <div className="grid grid-cols-3 gap-2">
                {categories.map((cat) => (
                  <button
                    key={cat.value}
                    type="button"
                    onClick={() => setFormData({ ...formData, category: cat.value })}
                    className={`p-3 rounded-lg border text-sm flex items-center gap-2 transition-colors ${
                      formData.category === cat.value
                        ? 'bg-primary/20 border-primary text-primary'
                        : 'bg-secondary/30 border-border hover:border-primary/50'
                    }`}
                    data-testid={`category-${cat.value}`}
                  >
                    <span>{cat.icon}</span>
                    <span>{cat.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Notes */}
            <div>
              <label className="block text-sm font-medium mb-2">Notes</label>
              <textarea
                value={formData.notes}
                onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                placeholder="Additional notes..."
                rows={3}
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
