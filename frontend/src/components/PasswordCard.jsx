import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Eye, EyeOff, Copy, Check, Globe, Pencil, Trash2, MoreVertical, Clock, RotateCcw, AlertTriangle } from 'lucide-react';\nimport { toast } from 'sonner';
import { decryptPassword, getSessionKey, isEncryptionReady } from '@/lib/encryption';

const statusColors = {
  pending: 'text-blue-500 bg-blue-500/10',
  success: 'text-green-500 bg-green-500/10',
  failed: 'text-red-500 bg-red-500/10',
  manual_required: 'text-yellow-500 bg-yellow-500/10',
  disabled: 'text-gray-500 bg-gray-500/10',
};

export function PasswordCard({ entry, onEdit, onDelete, onRotate }) {
  const [showPassword, setShowPassword] = useState(false);
  const [copied, setCopied] = useState(null);
  const [showMenu, setShowMenu] = useState(false);
  const [decryptedPassword, setDecryptedPassword] = useState(null);
  const [decrypting, setDecrypting] = useState(false);

  useEffect(() => {
    // Decrypt password when showing
    const decrypt = async () => {
      if (showPassword && !decryptedPassword && isEncryptionReady()) {
        setDecrypting(true);
        try {
          const key = getSessionKey();
          const password = await decryptPassword(
            entry.encrypted_password,
            entry.encrypted_iv,
            key
          );
          setDecryptedPassword(password);
        } catch (error) {
          console.error('Decryption failed:', error);
          setDecryptedPassword('[Decryption failed]');
        } finally {
          setDecrypting(false);
        }
      }
    };
    decrypt();
  }, [showPassword, entry.encrypted_password, entry.encrypted_iv, decryptedPassword]);

  const copyToClipboard = async (text, type) => {
    if (type === 'password' && !decryptedPassword) {
      // Decrypt first
      if (isEncryptionReady()) {
        const key = getSessionKey();
        const password = await decryptPassword(entry.encrypted_password, entry.encrypted_iv, key);
        if (password) {
          await navigator.clipboard.writeText(password);
          setDecryptedPassword(password);
        }
      }
    } else {
      await navigator.clipboard.writeText(text);
    }
    setCopied(type);
    toast.success(`${type === 'password' ? 'Password' : 'Username'} copied!`);
    setTimeout(() => setCopied(null), 2000);
  };

  const getRotationInfo = () => {
    if (!entry.auto_rotate) return null;
    if (entry.next_rotation) {
      const date = new Date(entry.next_rotation);
      const now = new Date();
      const diffDays = Math.ceil((date - now) / (1000 * 60 * 60 * 24));
      if (diffDays < 0) return { text: 'Overdue', urgent: true };
      if (diffDays === 0) return { text: 'Today', urgent: true };
      if (diffDays <= 7) return { text: `${diffDays}d`, urgent: false };
      return { text: `${diffDays}d`, urgent: false };
    }
    return null;
  };

  const rotationInfo = getRotationInfo();

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      className="relative bg-card border border-border/50 rounded-lg p-5 hover:border-primary/50 hover:shadow-[0_0_30px_rgba(37,99,235,0.1)] transition-all duration-300 group"
      data-testid={`password-card-${entry.id}`}
    >
      {/* Status Badge */}
      {entry.rotation_status && entry.rotation_status !== 'disabled' && (
        <div className={`absolute top-3 right-12 px-2 py-1 rounded text-xs font-medium ${statusColors[entry.rotation_status] || statusColors.pending}`}>
          {entry.rotation_status === 'manual_required' ? (
            <span className="flex items-center gap-1">
              <AlertTriangle className="w-3 h-3" /> Manual
            </span>
          ) : entry.rotation_status}
        </div>
      )}

      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className="w-10 h-10 bg-primary/20 rounded-lg flex items-center justify-center flex-shrink-0">
            <Globe className="w-5 h-5 text-primary" />
          </div>
          <div className="min-w-0">
            <h3 className="font-heading font-semibold text-lg truncate">{entry.title}</h3>
            {entry.url && (
              <a
                href={entry.url.startsWith('http') ? entry.url : `https://${entry.url}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-muted-foreground hover:text-primary truncate block transition-colors"
              >
                {entry.url.replace(/^https?:\/\//, '').split('/')[0]}
              </a>
            )}
          </div>
        </div>

        {/* Actions Menu */}
        <div className="relative">
          <button
            onClick={() => setShowMenu(!showMenu)}
            className="p-2 hover:bg-white/10 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
            data-testid={`password-menu-${entry.id}`}
          >
            <MoreVertical className="w-5 h-5" />
          </button>
          {showMenu && (
            <div className="absolute right-0 top-full mt-1 bg-popover border border-border rounded-lg shadow-xl py-1 z-10 min-w-[140px]">
              <button
                onClick={() => {
                  setShowMenu(false);
                  onEdit(entry);
                }}
                className="w-full px-4 py-2 text-left hover:bg-white/5 flex items-center gap-2 text-sm"
                data-testid={`edit-password-${entry.id}`}
              >
                <Pencil className="w-4 h-4" /> Edit
              </button>
              {onRotate && entry.auto_rotate && (
                <button
                  onClick={() => {
                    setShowMenu(false);
                    onRotate(entry.id);
                  }}
                  className="w-full px-4 py-2 text-left hover:bg-white/5 flex items-center gap-2 text-sm text-primary"
                  data-testid={`rotate-password-${entry.id}`}
                >
                  <RotateCcw className="w-4 h-4" /> Rotate Now
                </button>
              )}
              <button
                onClick={() => {
                  setShowMenu(false);
                  onDelete(entry.id);
                }}
                className="w-full px-4 py-2 text-left hover:bg-white/5 flex items-center gap-2 text-sm text-red-400"
                data-testid={`delete-password-${entry.id}`}
              >
                <Trash2 className="w-4 h-4" /> Delete
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Username */}
      <div className="mb-3">
        <label className="text-xs text-muted-foreground uppercase tracking-wider">Username</label>
        <div className="flex items-center justify-between mt-1">
          <span className="font-mono text-sm truncate">{entry.username}</span>
          <button
            onClick={() => copyToClipboard(entry.username, 'username')}
            className="p-1.5 hover:bg-white/10 rounded transition-colors flex-shrink-0"
            data-testid={`copy-username-${entry.id}`}
          >
            {copied === 'username' ? (
              <Check className="w-4 h-4 text-green-500" />
            ) : (
              <Copy className="w-4 h-4 text-muted-foreground" />
            )}
          </button>
        </div>
      </div>

      {/* Password */}
      <div>
        <label className="text-xs text-muted-foreground uppercase tracking-wider">Password</label>
        <div className="flex items-center justify-between mt-1">
          <span className="font-mono text-sm">
            {decrypting ? (
              <span className="text-muted-foreground">Decrypting...</span>
            ) : showPassword && decryptedPassword ? (
              decryptedPassword
            ) : (
              '••••••••••••'
            )}
          </span>
          <div className="flex items-center gap-1 flex-shrink-0">
            <button
              onClick={() => setShowPassword(!showPassword)}
              className="p-1.5 hover:bg-white/10 rounded transition-colors"
              data-testid={`toggle-password-${entry.id}`}
            >
              {showPassword ? (
                <EyeOff className="w-4 h-4 text-muted-foreground" />
              ) : (
                <Eye className="w-4 h-4 text-muted-foreground" />
              )}
            </button>
            <button
              onClick={() => copyToClipboard(decryptedPassword, 'password')}
              className="p-1.5 hover:bg-white/10 rounded transition-colors"
              data-testid={`copy-password-${entry.id}`}
            >
              {copied === 'password' ? (
                <Check className="w-4 h-4 text-green-500" />
              ) : (
                <Copy className="w-4 h-4 text-muted-foreground" />
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Rotation Info */}
      {entry.auto_rotate && rotationInfo && (
        <div className="mt-3 pt-3 border-t border-border/50 flex items-center justify-between">
          <span className="text-xs text-muted-foreground flex items-center gap-1">
            <Clock className="w-3 h-3" />
            Next rotation
          </span>
          <span className={`text-xs font-medium ${rotationInfo.urgent ? 'text-orange-500' : 'text-muted-foreground'}`}>
            {rotationInfo.text}
          </span>
        </div>
      )}

      {/* Notes */}
      {entry.notes && (
        <div className="mt-3 pt-3 border-t border-border/50">
          <p className="text-sm text-muted-foreground line-clamp-2">{entry.notes}</p>
        </div>
      )}
    </motion.div>
  );
}
