import { motion } from 'framer-motion';
import { Sidebar } from '@/components/Sidebar';
import { PasswordGenerator } from '@/components/PasswordGenerator';

export function GeneratorPage() {
  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-2xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-10"
          >
            <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">Password Generator</h1>
            <p className="text-muted-foreground">Create strong, unique passwords for your accounts</p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <PasswordGenerator />
          </motion.div>

          {/* Tips */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="mt-10 bg-card border border-border/50 rounded-xl p-6"
          >
            <h3 className="font-heading font-semibold mb-4">Password Security Tips</h3>
            <ul className="space-y-3 text-muted-foreground">
              <li className="flex items-start gap-3">
                <span className="text-primary">1.</span>
                Use at least 12-16 characters for maximum security
              </li>
              <li className="flex items-start gap-3">
                <span className="text-primary">2.</span>
                Include a mix of uppercase, lowercase, numbers, and symbols
              </li>
              <li className="flex items-start gap-3">
                <span className="text-primary">3.</span>
                Never reuse passwords across different accounts
              </li>
              <li className="flex items-start gap-3">
                <span className="text-primary">4.</span>
                Avoid personal information like names, birthdays, or common words
              </li>
              <li className="flex items-start gap-3">
                <span className="text-primary">5.</span>
                Update your passwords regularly, especially for sensitive accounts
              </li>
            </ul>
          </motion.div>
        </div>
      </main>
    </div>
  );
}
