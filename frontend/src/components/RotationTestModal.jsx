import { useState } from 'react';
import { X, Play, CheckCircle, XCircle, TestTube, Image as ImageIcon } from 'lucide-react';
import { rotationAPI } from '@/lib/api';
import { toast } from 'sonner';

export function RotationTestModal({ isOpen, onClose }) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [url, setUrl] = useState('https://github.com');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [dryRun, setDryRun] = useState(true);

  const handleTest = async (e) => {
    e.preventDefault();
    if (!url || !username || !password) {
      toast.error('Please fill in all fields');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const response = await rotationAPI.testRotation({ url, username, password, dry_run: dryRun });
      setResult(response.data);
      if (response.data.success) {
        toast.success('Test successful!');
      } else {
        toast.error('Test failed');
      }
    } catch (error) {
      toast.error('Test failed');
      setResult({ success: false, message: String(error), screenshots: [] });
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div onClick={onClose} className="absolute inset-0 bg-black/80 backdrop-blur-sm" />

      <div className="relative w-full max-w-2xl bg-card border border-border/50 rounded-xl shadow-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-6 border-b border-border/50">
          <h2 className="text-xl font-heading font-semibold flex items-center gap-2">
            <TestTube className="w-5 h-5 text-primary" />
            Test Password Rotation
          </h2>
          <button onClick={onClose} className="p-2 hover:bg-white/5 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleTest} className="p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">Website URL</label>
            <select
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3"
            >
              <option value="https://github.com">GitHub</option>
              <option value="https://gmail.com">Google/Gmail</option>
              <option value="https://facebook.com">Facebook</option>
              <option value="https://twitter.com">Twitter/X</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Username/Email</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Your username"
              className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-2">Current Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Your password"
              className="w-full bg-secondary/50 border border-border rounded-lg px-4 py-3"
            />
          </div>

          <div className="p-4 bg-secondary/30 rounded-lg">
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={dryRun}
                onChange={(e) => setDryRun(e.target.checked)}
                className="w-5 h-5 accent-primary"
              />
              <div>
                <div className="font-medium">Dry Run Mode</div>
                <p className="text-xs text-muted-foreground">Test login only - NO password change</p>
              </div>
            </label>
          </div>

          {!dryRun && (
            <div className="p-4 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm">
              Warning: This will change your password!
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-primary text-primary-foreground py-3 px-4 rounded-lg font-medium disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {loading ? 'Testing... (30-60s)' : 'Run Test'}
            {!loading && <Play className="w-5 h-5" />}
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
              {result.success ? 'Success' : 'Failed'}
            </h3>
            <p className="text-sm text-muted-foreground mb-4">{result.message}</p>

            {result.screenshots && result.screenshots.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-2">Screenshots</h4>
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
              <div className="mt-4 p-3 bg-green-500/10 rounded-lg">
                <p className="text-sm text-green-400">New password: {result.new_password}</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
