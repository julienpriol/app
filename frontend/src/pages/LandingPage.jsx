import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Shield, Lock, Key, Zap, ChevronRight, Check, Menu, X } from 'lucide-react';
import { useAuth } from '@/lib/auth';

const features = [
  {
    icon: Lock,
    title: 'Military-Grade Encryption',
    description: 'AES-256 encryption keeps your passwords unbreakable'
  },
  {
    icon: Key,
    title: 'Secure Password Generator',
    description: 'Create strong, unique passwords with one click'
  },
  {
    icon: Zap,
    title: 'One-Click Access',
    description: 'Copy credentials instantly when you need them'
  },
  {
    icon: Shield,
    title: 'Zero-Knowledge Architecture',
    description: 'Only you can access your vault, not even us'
  }
];

const benefits = [
  'Unlimited password storage',
  'Cross-device sync',
  'Secure password sharing',
  'Password health reports',
  'Two-factor authentication',
  'Browser extension'
];

export function LandingPage() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleGetStarted = () => {
    if (isAuthenticated) {
      navigate('/dashboard');
    } else {
      navigate('/register');
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Bannière personnalisée Lockpass */}
      <div style={{
        background: 'linear-gradient(90deg, #fbbf24 0%, #f59e42 100%)',
        color: '#1f2937',
        padding: '18px',
        textAlign: 'center',
        fontWeight: 'bold',
        fontSize: '1.25rem',
        zIndex: 1000,
        letterSpacing: '0.5px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.04)'
      }}>
        🚀 Bienvenue sur Lockpass ! <span style={{color:'#2563eb'}}>Protégez vos mots de passe en toute simplicité.</span>
      </div>
      {/* Navbar */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary/20 rounded-lg flex items-center justify-center">
              <Shield className="w-6 h-6 text-primary" />
            </div>
            <span className="font-heading font-bold text-xl">LockInPass</span>
          </Link>

          {/* Desktop Nav */}
          <div className="hidden md:flex items-center gap-8">
            <a href="#features" className="text-muted-foreground hover:text-foreground transition-colors">Features</a>
            <a href="#security" className="text-muted-foreground hover:text-foreground transition-colors">Security</a>
          </div>

          <div className="hidden md:flex items-center gap-4">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="bg-primary text-primary-foreground px-6 py-2.5 rounded-lg font-medium glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow"
                data-testid="dashboard-link"
              >
                Dashboard
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-muted-foreground hover:text-foreground px-4 py-2 transition-colors"
                  data-testid="login-nav-link"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="bg-primary text-primary-foreground px-6 py-2.5 rounded-lg font-medium glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow"
                  data-testid="register-nav-link"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>

          {/* Mobile Menu Button */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2"
            data-testid="mobile-menu-toggle"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {/* Mobile Menu */}
        {mobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="md:hidden bg-card border-t border-border/50 p-6 space-y-4"
          >
            <a href="#features" className="block py-2 text-muted-foreground hover:text-foreground">Features</a>
            <a href="#security" className="block py-2 text-muted-foreground hover:text-foreground">Security</a>
            <div className="pt-4 border-t border-border/50 space-y-3">
              {isAuthenticated ? (
                <Link
                  to="/dashboard"
                  className="block w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium text-center"
                >
                  Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="block w-full border border-border py-3 rounded-lg font-medium text-center"
                  >
                    Sign In
                  </Link>
                  <Link
                    to="/register"
                    className="block w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium text-center"
                  >
                    Get Started
                  </Link>
                </>
              )}
            </div>
          </motion.div>
        )}
      </nav>

      {/* Hero Section */}
      {/* temporary update indicator to check deployment */}
      <div className="w-full text-center bg-yellow-100 text-yellow-800 py-2 font-medium">
        Mise à jour front : 22 février 2026 ✅
      </div>
      <section className="pt-32 pb-20 px-6 relative overflow-hidden">
        <div className="absolute inset-0 hero-glow" />
        <div className="max-w-7xl mx-auto relative">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
            >
              <div className="inline-flex items-center gap-2 bg-primary/10 border border-primary/20 rounded-full px-4 py-2 mb-6">
                <Shield className="w-4 h-4 text-primary" />
                <span className="text-sm text-primary">Secure Password Manager</span>
              </div>
              
              <h1 className="text-4xl md:text-6xl lg:text-7xl font-heading font-bold leading-tight mb-6">
                Your Passwords,{' '}
                <span className="text-primary">Locked In</span>
              </h1>
              
              <p className="text-lg md:text-xl text-muted-foreground mb-8 max-w-lg">
                Military-grade encryption for your digital life. Store, generate, and manage 
                passwords with confidence.
              </p>

              <div className="flex flex-col sm:flex-row gap-4">
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={handleGetStarted}
                  className="bg-primary text-primary-foreground px-8 py-4 rounded-lg font-medium text-lg flex items-center justify-center gap-2 glow-primary hover:shadow-[0_0_40px_rgba(37,99,235,0.5)] transition-shadow"
                  data-testid="hero-get-started-btn"
                >
                  Get Started Free
                  <ChevronRight className="w-5 h-5" />
                </motion.button>
                <Link
                  to="/login"
                  className="border border-border px-8 py-4 rounded-lg font-medium text-lg flex items-center justify-center gap-2 hover:bg-white/5 transition-colors"
                  data-testid="hero-login-btn"
                >
                  Sign In
                </Link>
              </div>

              {/* Trust indicators */}
              <div className="flex items-center gap-6 mt-10 pt-10 border-t border-border/50">
                <div>
                  <p className="text-2xl font-heading font-bold">256-bit</p>
                  <p className="text-sm text-muted-foreground">AES Encryption</p>
                </div>
                <div className="h-10 w-px bg-border" />
                <div>
                  <p className="text-2xl font-heading font-bold">Zero</p>
                  <p className="text-sm text-muted-foreground">Knowledge</p>
                </div>
                <div className="h-10 w-px bg-border" />
                <div>
                  <p className="text-2xl font-heading font-bold">100%</p>
                  <p className="text-sm text-muted-foreground">Private</p>
                </div>
              </div>
            </motion.div>

            {/* Hero Visual */}
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.6, delay: 0.2 }}
              className="hidden lg:block"
            >
              <div className="relative">
                <div className="absolute inset-0 bg-primary/20 blur-3xl rounded-full" />
                <div className="relative bg-card border border-border/50 rounded-2xl p-8 backdrop-blur-xl">
                  <div className="space-y-4">
                    {/* Mock password entries */}
                    {['Gmail', 'GitHub', 'Twitter'].map((name, i) => (
                      <motion.div
                        key={name}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: 0.4 + i * 0.1 }}
                        className="flex items-center gap-4 p-4 bg-secondary/50 rounded-lg"
                      >
                        <div className="w-10 h-10 bg-primary/20 rounded-lg flex items-center justify-center">
                          <Lock className="w-5 h-5 text-primary" />
                        </div>
                        <div className="flex-1">
                          <p className="font-medium">{name}</p>
                          <p className="text-sm text-muted-foreground font-mono">••••••••••••</p>
                        </div>
                        <div className="w-8 h-8 bg-green-500/20 rounded-full flex items-center justify-center">
                          <Check className="w-4 h-4 text-green-500" />
                        </div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20 px-6 bg-card/30">
        <div className="max-w-7xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-5xl font-heading font-bold mb-4">Built for Security</h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Every feature is designed with your security and privacy in mind
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
                className="bg-card border border-border/50 rounded-xl p-6 hover:border-primary/50 hover:shadow-[0_0_30px_rgba(37,99,235,0.1)] transition-all duration-300 group"
              >
                <div className="w-12 h-12 bg-primary/20 rounded-xl flex items-center justify-center mb-4 group-hover:bg-primary/30 transition-colors">
                  <feature.icon className="w-6 h-6 text-primary" />
                </div>
                <h3 className="font-heading font-semibold text-lg mb-2">{feature.title}</h3>
                <p className="text-muted-foreground">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Security Section */}
      <section id="security" className="py-20 px-6">
        <div className="max-w-7xl mx-auto">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
            >
              <h2 className="text-3xl md:text-5xl font-heading font-bold mb-6">
                Everything You Need,{' '}
                <span className="text-primary">Nothing You Don't</span>
              </h2>
              <p className="text-lg text-muted-foreground mb-8">
                LockInPass gives you complete control over your digital security 
                without the complexity.
              </p>

              <div className="grid grid-cols-2 gap-4">
                {benefits.map((benefit, i) => (
                  <motion.div
                    key={benefit}
                    initial={{ opacity: 0, x: -10 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-center gap-3"
                  >
                    <div className="w-5 h-5 bg-green-500/20 rounded-full flex items-center justify-center flex-shrink-0">
                      <Check className="w-3 h-3 text-green-500" />
                    </div>
                    <span className="text-sm">{benefit}</span>
                  </motion.div>
                ))}
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, x: 20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              className="relative"
            >
              <div className="absolute inset-0 bg-primary/10 blur-3xl rounded-full" />
              <div className="relative bg-card border border-border/50 rounded-2xl p-8">
                <div className="flex items-center gap-4 mb-6">
                  <div className="w-14 h-14 bg-primary/20 rounded-xl flex items-center justify-center">
                    <Shield className="w-8 h-8 text-primary" />
                  </div>
                  <div>
                    <p className="font-heading font-semibold text-xl">Security Score</p>
                    <p className="text-muted-foreground">Your vault strength</p>
                  </div>
                </div>
                <div className="h-4 bg-secondary rounded-full overflow-hidden mb-4">
                  <motion.div
                    initial={{ width: 0 }}
                    whileInView={{ width: '95%' }}
                    viewport={{ once: true }}
                    transition={{ duration: 1, delay: 0.3 }}
                    className="h-full bg-green-500 rounded-full"
                  />
                </div>
                <p className="text-center text-2xl font-heading font-bold text-green-500">95% Excellent</p>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-6">
        <div className="max-w-4xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="bg-card border border-border/50 rounded-2xl p-8 md:p-12 text-center relative overflow-hidden"
          >
            <div className="absolute inset-0 hero-glow opacity-50" />
            <div className="relative">
              <h2 className="text-3xl md:text-4xl font-heading font-bold mb-4">
                Start Protecting Your Passwords Today
              </h2>
              <p className="text-lg text-muted-foreground mb-8 max-w-xl mx-auto">
                Join thousands of users who trust LockInPass to secure their digital lives.
              </p>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={handleGetStarted}
                className="bg-primary text-primary-foreground px-8 py-4 rounded-lg font-medium text-lg glow-primary hover:shadow-[0_0_40px_rgba(37,99,235,0.5)] transition-shadow"
                data-testid="cta-get-started-btn"
              >
                Get Started Free
              </motion.button>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border/50 py-10 px-6">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Shield className="w-6 h-6 text-primary" />
            <span className="font-heading font-bold">LockInPass</span>
          </div>
          <p className="text-sm text-muted-foreground">
            © {new Date().getFullYear()} LockInPass. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  );
}
