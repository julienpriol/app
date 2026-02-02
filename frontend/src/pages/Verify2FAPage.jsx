import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Shield, KeyRound } from 'lucide-react';
import { useAuth } from '@/lib/auth';
import { toast } from 'sonner';

export function Verify2FAPage() {
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const { verify2FA } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!code || code.length < 6) {
      toast.error('Please enter a valid 6-digit code');
      return;
    }

    setLoading(true);
    try {
      await verify2FA(code);
      toast.success('2FA verified!');
      navigate('/dashboard');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid 2FA code');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="flex items-center gap-3 mb-8 justify-center">
          <div className="w-16 h-16 bg-primary/20 rounded-xl flex items-center justify-center">
            <Shield className="w-10 h-10 text-primary" />
          </div>
        </div>

        <h2 className="text-3xl font-heading font-bold mb-2 text-center">Two-Factor Authentication</h2>
        <p className="text-muted-foreground mb-8 text-center">
          Enter the 6-digit code from your authenticator app
        </p>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <div className="relative">
              <KeyRound className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
              <input
                type="text"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="000000"
                maxLength={6}
                className="w-full bg-card border border-border rounded-lg pl-12 pr-4 py-4 text-center text-2xl font-mono tracking-widest focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                data-testid="totp-code-input"
                autoFocus
              />
            </div>
            <p className="text-xs text-muted-foreground mt-2 text-center">
              Or enter a backup code
            </p>
          </div>

          <motion.button
            whileHover={{ scale: 1.01 }}
            whileTap={{ scale: 0.99 }}
            type="submit"
            disabled={loading || code.length < 6}
            className="w-full bg-primary text-primary-foreground py-4 rounded-lg font-medium glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow disabled:opacity-50"
            data-testid="verify-2fa-btn"
          >
            {loading ? 'Verifying...' : 'Verify & Continue'}
          </motion.button>
        </form>

        <p className="mt-8 text-center text-sm text-muted-foreground">
          Lost access to your authenticator?{' '}
          <button className="text-primary hover:underline">
            Use backup code
          </button>
        </p>
      </motion.div>
    </div>
  );
}
