import { useState } from 'react';
import { motion } from 'framer-motion';
import { Eye, EyeOff, Copy, Check, Globe, Pencil, Trash2, MoreVertical } from 'lucide-react';
import { toast } from 'sonner';

const categoryIcons = {
  general: '🔑',
  social: '💬',
  finance: '💳',
  work: '💼',
  shopping: '🛒',
  entertainment: '🎮',
};

const categoryColors = {
  general: 'from-gray-500/20 to-gray-600/20',
  social: 'from-blue-500/20 to-blue-600/20',
  finance: 'from-green-500/20 to-green-600/20',
  work: 'from-purple-500/20 to-purple-600/20',
  shopping: 'from-orange-500/20 to-orange-600/20',
  entertainment: 'from-pink-500/20 to-pink-600/20',
};

export function PasswordCard({ entry, onEdit, onDelete }) {
  const [showPassword, setShowPassword] = useState(false);
  const [copied, setCopied] = useState(null);
  const [showMenu, setShowMenu] = useState(false);

  const copyToClipboard = async (text, type) => {
    await navigator.clipboard.writeText(text);
    setCopied(type);
    toast.success(`${type === 'password' ? 'Password' : 'Username'} copied!`);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      className={`relative bg-gradient-to-br ${categoryColors[entry.category] || categoryColors.general} bg-card border border-border/50 rounded-lg p-5 hover:border-primary/50 hover:shadow-[0_0_30px_rgba(37,99,235,0.1)] transition-all duration-300 group`}
      data-testid={`password-card-${entry.id}`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <span className="text-2xl" role="img" aria-label={entry.category}>
            {categoryIcons[entry.category] || categoryIcons.general}
          </span>
          <div>
            <h3 className="font-heading font-semibold text-lg">{entry.title}</h3>
            {entry.website && (
              <a
                href={entry.website.startsWith('http') ? entry.website : `https://${entry.website}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-muted-foreground hover:text-primary flex items-center gap-1 transition-colors"
              >
                <Globe className="w-3 h-3" />
                {entry.website.replace(/^https?:\/\//, '').split('/')[0]}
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
            <div className="absolute right-0 top-full mt-1 bg-popover border border-border rounded-lg shadow-xl py-1 z-10 min-w-[120px]">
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
          <span className="font-mono text-sm">{entry.username}</span>
          <button
            onClick={() => copyToClipboard(entry.username, 'username')}
            className="p-1.5 hover:bg-white/10 rounded transition-colors"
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
            {showPassword ? entry.password : '•'.repeat(Math.min(entry.password.length, 16))}
          </span>
          <div className="flex items-center gap-1">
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
              onClick={() => copyToClipboard(entry.password, 'password')}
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

      {/* Notes */}
      {entry.notes && (
        <div className="mt-3 pt-3 border-t border-border/50">
          <p className="text-sm text-muted-foreground line-clamp-2">{entry.notes}</p>
        </div>
      )}
    </motion.div>
  );
}
