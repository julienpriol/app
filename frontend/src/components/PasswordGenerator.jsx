import { useState, useCallback } from 'react';
import { motion } from 'framer-motion';
import { RefreshCw, Copy, Check, Shield, Settings2 } from 'lucide-react';
import { generatorAPI } from '@/lib/api';
import { toast } from 'sonner';

export function PasswordGenerator({ onSelect, compact = false }) {
  const [password, setPassword] = useState('');
  const [strength, setStrength] = useState({ strength: 0, label: 'Generate a password' });
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(false);
  const [showSettings, setShowSettings] = useState(!compact);
  
  const [options, setOptions] = useState({
    length: 16,
    include_uppercase: true,
    include_lowercase: true,
    include_numbers: true,
    include_symbols: true,
  });

  const generatePassword = useCallback(async () => {
    setLoading(true);
    try {
      const response = await generatorAPI.generate(options);
      setPassword(response.data.password);
      setStrength({
        strength: response.data.strength,
        label: response.data.strength_label,
      });
    } catch (error) {
      toast.error('Failed to generate password');
    } finally {
      setLoading(false);
    }
  }, [options]);

  const copyPassword = async () => {
    if (!password) return;
    await navigator.clipboard.writeText(password);
    setCopied(true);
    toast.success('Password copied!');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSelect = () => {
    if (password && onSelect) {
      onSelect(password);
      toast.success('Password selected!');
    }
  };

  const strengthColors = [
    'bg-red-500',
    'bg-orange-500',
    'bg-yellow-500',
    'bg-lime-500',
    'bg-green-500',
    'bg-emerald-500',
  ];

  return (
    <div className={`${compact ? '' : 'bg-card border border-border/50 rounded-lg p-6'}`}>
      {!compact && (
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-heading font-semibold flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary" />
            Password Generator
          </h3>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 hover:bg-white/5 rounded-lg transition-colors"
            data-testid="toggle-settings-btn"
          >
            <Settings2 className="w-5 h-5 text-muted-foreground" />
          </button>
        </div>
      )}

      {/* Generated Password Display */}
      <div className="relative mb-4">
        <div className="bg-secondary/50 border border-border rounded-lg p-4 font-mono text-lg break-all min-h-[60px] flex items-center">
          {password || <span className="text-muted-foreground">Click generate to create a password</span>}
        </div>
        <div className="absolute right-2 top-1/2 -translate-y-1/2 flex gap-2">
          <motion.button
            whileTap={{ scale: 0.95 }}
            onClick={copyPassword}
            disabled={!password}
            className="p-2 hover:bg-white/10 rounded-lg transition-colors disabled:opacity-50"
            data-testid="copy-generated-password-btn"
          >
            {copied ? <Check className="w-5 h-5 text-green-500" /> : <Copy className="w-5 h-5" />}
          </motion.button>
        </div>
      </div>

      {/* Strength Indicator */}
      {password && (
        <div className="mb-4">
          <div className="flex justify-between text-sm mb-2">
            <span className="text-muted-foreground">Strength</span>
            <span className={strength.strength >= 4 ? 'text-green-500' : strength.strength >= 2 ? 'text-yellow-500' : 'text-red-500'}>
              {strength.label}
            </span>
          </div>
          <div className="flex gap-1">
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className={`h-1.5 flex-1 rounded-full transition-colors ${
                  i < strength.strength ? strengthColors[strength.strength - 1] || 'bg-green-500' : 'bg-secondary'
                }`}
              />
            ))}
          </div>
        </div>
      )}

      {/* Settings */}
      {showSettings && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          exit={{ opacity: 0, height: 0 }}
          className="space-y-4 mb-4"
        >
          {/* Length Slider */}
          <div>
            <div className="flex justify-between text-sm mb-2">
              <span className="text-muted-foreground">Length</span>
              <span className="font-mono">{options.length}</span>
            </div>
            <input
              type="range"
              min="8"
              max="32"
              value={options.length}
              onChange={(e) => setOptions({ ...options, length: parseInt(e.target.value) })}
              className="w-full accent-primary"
              data-testid="length-slider"
            />
          </div>

          {/* Character Options */}
          <div className="grid grid-cols-2 gap-3">
            {[
              { key: 'include_uppercase', label: 'A-Z' },
              { key: 'include_lowercase', label: 'a-z' },
              { key: 'include_numbers', label: '0-9' },
              { key: 'include_symbols', label: '!@#$' },
            ].map(({ key, label }) => (
              <label
                key={key}
                className="flex items-center gap-3 p-3 bg-secondary/30 rounded-lg cursor-pointer hover:bg-secondary/50 transition-colors"
              >
                <input
                  type="checkbox"
                  checked={options[key]}
                  onChange={(e) => setOptions({ ...options, [key]: e.target.checked })}
                  className="w-4 h-4 accent-primary"
                  data-testid={`option-${key}`}
                />
                <span className="font-mono text-sm">{label}</span>
              </label>
            ))}
          </div>
        </motion.div>
      )}

      {/* Actions */}
      <div className="flex gap-3">
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={generatePassword}
          disabled={loading}
          className="flex-1 bg-primary text-primary-foreground py-3 px-4 rounded-lg font-medium flex items-center justify-center gap-2 glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow disabled:opacity-50"
          data-testid="generate-password-btn"
        >
          <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
          Generate
        </motion.button>
        {onSelect && password && (
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={handleSelect}
            className="bg-secondary text-secondary-foreground py-3 px-6 rounded-lg font-medium hover:bg-secondary/80 transition-colors"
            data-testid="use-password-btn"
          >
            Use This
          </motion.button>
        )}
      </div>
    </div>
  );
}
