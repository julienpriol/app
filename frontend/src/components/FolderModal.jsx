import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Folder, Shield, Clock } from 'lucide-react';
import { foldersAPI } from '@/lib/api';
import { toast } from 'sonner';

const icons = [
  { value: 'folder', label: 'Folder', emoji: '📁' },
  { value: 'work', label: 'Work', emoji: '💼' },
  { value: 'finance', label: 'Finance', emoji: '💳' },
  { value: 'social', label: 'Social', emoji: '💬' },
  { value: 'shopping', label: 'Shopping', emoji: '🛒' },
  { value: 'entertainment', label: 'Entertainment', emoji: '🎮' },
  { value: 'health', label: 'Health', emoji: '🏥' },
  { value: 'travel', label: 'Travel', emoji: '✈️' },
];

const rotationOptions = [
  { value: 7, label: '7 days' },
  { value: 14, label: '14 days' },
  { value: 30, label: '30 days' },
  { value: 60, label: '60 days' },
  { value: 90, label: '90 days' },
  { value: 180, label: '6 months' },
  { value: 365, label: '1 year' },
];

export function FolderModal({ isOpen, onClose, onSuccess, editFolder = null }) {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    rotation_days: 30,
    icon: 'folder',
    require_2fa_to_view: false,
  });

  useEffect(() => {
    if (editFolder) {
      setFormData({
        name: editFolder.name,
        rotation_days: editFolder.rotation_days,
        icon: editFolder.icon,
        require_2fa_to_view: editFolder.require_2fa_to_view,
      });
    } else {
      setFormData({
        name: '',
        rotation_days: 30,
        icon: 'folder',
        require_2fa_to_view: false,
      });
    }
  }, [editFolder, isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name) {
      toast.error('Please enter a folder name');
      return;
    }

    setLoading(true);
    try {
      if (editFolder) {
        await foldersAPI.update(editFolder.id, formData);
        toast.success('Folder updated!');
      } else {
        await foldersAPI.create(formData);
        toast.success('Folder created!');
      }
      onSuccess();
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save folder');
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
          className="relative w-full max-w-md bg-card border border-border/50 rounded-xl shadow-2xl"
          data-testid="folder-modal"
        >
          <div className="flex items-center justify-between p-6 border-b border-border/50">
            <h2 className="text-xl font-heading font-semibold flex items-center gap-2">
              <Folder className="w-5 h-5 text-primary" />
              {editFolder ? 'Edit Folder' : 'Create Folder'}
            </h2>
            <button
              onClick={onClose}
              className="p-2 hover:bg-white/5 rounded-lg transition-colors"
              data-testid="close-folder-modal"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="p-6 space-y-5">
            {/* Name */}
            <div>
              <label className="block text-sm font-medium mb-2">Folder Name *</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="e.g., Banking, Social Media"
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="folder-name-input"
              />
            </div>

            {/* Icon */}
            <div>
              <label className="block text-sm font-medium mb-2">Icon</label>
              <div className="grid grid-cols-4 gap-2">
                {icons.map((icon) => (
                  <button
                    key={icon.value}
                    type="button"
                    onClick={() => setFormData({ ...formData, icon: icon.value })}
                    className={`p-3 rounded-lg border text-center transition-colors ${
                      formData.icon === icon.value
                        ? 'bg-primary/20 border-primary'
                        : 'bg-secondary/30 border-border hover:border-primary/50'
                    }`}
                    data-testid={`icon-${icon.value}`}
                  >
                    <span className="text-xl">{icon.emoji}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Rotation Period */}
            <div>
              <label className="block text-sm font-medium mb-2 flex items-center gap-2">
                <Clock className="w-4 h-4 text-primary" />
                Auto-Rotation Period
              </label>
              <select
                value={formData.rotation_days}
                onChange={(e) => setFormData({ ...formData, rotation_days: parseInt(e.target.value) })}
                className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="rotation-days-select"
              >
                {rotationOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <p className="text-xs text-muted-foreground mt-1">
                Passwords in this folder will be rotated every {formData.rotation_days} days
              </p>
            </div>

            {/* Extra Security */}
            <div className="p-4 bg-secondary/30 rounded-lg border border-border/50">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.require_2fa_to_view}
                  onChange={(e) => setFormData({ ...formData, require_2fa_to_view: e.target.checked })}
                  className="w-5 h-5 accent-primary rounded"
                  data-testid="require-2fa-checkbox"
                />
                <div>
                  <div className="flex items-center gap-2 font-medium">
                    <Shield className="w-4 h-4 text-primary" />
                    Extra Protection
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Require 2FA confirmation to view passwords in this folder
                  </p>
                </div>
              </label>
            </div>

            {/* Actions */}
            <div className="flex gap-3 pt-4">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 py-3 px-4 border border-border rounded-lg hover:bg-white/5 transition-colors"
                data-testid="cancel-folder-btn"
              >
                Cancel
              </button>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                type="submit"
                disabled={loading}
                className="flex-1 bg-primary text-primary-foreground py-3 px-4 rounded-lg font-medium glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow disabled:opacity-50"
                data-testid="save-folder-btn"
              >
                {loading ? 'Saving...' : editFolder ? 'Update' : 'Create Folder'}
              </motion.button>
            </div>
          </form>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
