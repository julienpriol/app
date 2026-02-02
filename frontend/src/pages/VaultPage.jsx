import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Plus, Key, Grid3X3, List, X, Folder } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { PasswordCard } from '@/components/PasswordCard';
import { PasswordModal } from '@/components/PasswordModal';
import { passwordsAPI, foldersAPI } from '@/lib/api';
import { toast } from 'sonner';

export function VaultPage() {
  const [passwords, setPasswords] = useState([]);
  const [folders, setFolders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [selectedFolder, setSelectedFolder] = useState('all');
  const [viewMode, setViewMode] = useState('grid');
  const [showModal, setShowModal] = useState(false);
  const [editEntry, setEditEntry] = useState(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [passwordsRes, foldersRes] = await Promise.all([
        passwordsAPI.getAll(
          selectedFolder !== 'all' ? selectedFolder : undefined,
          search || undefined
        ),
        foldersAPI.getAll()
      ]);
      setPasswords(passwordsRes.data);
      setFolders(foldersRes.data);
    } catch (error) {
      toast.error('Failed to load passwords');
    } finally {
      setLoading(false);
    }
  }, [selectedFolder, search]);

  useEffect(() => {
    const debounce = setTimeout(fetchData, 300);
    return () => clearTimeout(debounce);
  }, [fetchData]);

  const handleEdit = (entry) => {
    setEditEntry(entry);
    setShowModal(true);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this password?')) return;
    try {
      await passwordsAPI.delete(id);
      toast.success('Password deleted');
      fetchData();
    } catch (error) {
      toast.error('Failed to delete password');
    }
  };

  const handleRotate = async (id) => {
    try {
      await passwordsAPI.rotate(id);
      toast.success('Rotation queued');
      fetchData();
    } catch (error) {
      toast.error('Failed to queue rotation');
    }
  };

  const handleModalClose = () => {
    setShowModal(false);
    setEditEntry(null);
  };

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar onAddPassword={() => setShowModal(true)} />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-6xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">Password Vault</h1>
            <p className="text-muted-foreground">Securely store and manage all your passwords</p>
          </motion.div>

          {/* Search and Filters */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="mb-8 space-y-4"
          >
            {/* Search Bar */}
            <div className="flex gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search passwords..."
                  className="w-full bg-card border border-border rounded-lg pl-12 pr-4 py-3 focus:border-primary focus:ring-1 focus:ring-primary/50 transition-colors"
                  data-testid="search-input"
                />
                {search && (
                  <button
                    onClick={() => setSearch('')}
                    className="absolute right-4 top-1/2 -translate-y-1/2 p-1 hover:bg-white/10 rounded"
                    data-testid="clear-search-btn"
                  >
                    <X className="w-4 h-4" />
                  </button>
                )}
              </div>

              <div className="hidden sm:flex border border-border rounded-lg overflow-hidden">
                <button
                  onClick={() => setViewMode('grid')}
                  className={`p-3 transition-colors ${viewMode === 'grid' ? 'bg-primary/20' : 'hover:bg-white/5'}`}
                  data-testid="grid-view-btn"
                >
                  <Grid3X3 className="w-5 h-5" />
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={`p-3 transition-colors ${viewMode === 'list' ? 'bg-primary/20' : 'hover:bg-white/5'}`}
                  data-testid="list-view-btn"
                >
                  <List className="w-5 h-5" />
                </button>
              </div>

              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setShowModal(true)}
                className="bg-primary text-primary-foreground px-6 rounded-lg font-medium flex items-center gap-2 glow-primary hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] transition-shadow"
                data-testid="add-password-vault-btn"
              >
                <Plus className="w-5 h-5" />
                <span className="hidden sm:inline">Add</span>
              </motion.button>
            </div>

            {/* Folder Filters */}
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setSelectedFolder('all')}
                className={`px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition-colors ${
                  selectedFolder === 'all'
                    ? 'bg-primary/20 border border-primary text-primary'
                    : 'bg-card border border-border hover:border-primary/50'
                }`}
                data-testid="filter-all"
              >
                <span>📊</span>
                <span>All</span>
              </button>
              <button
                onClick={() => setSelectedFolder('none')}
                className={`px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition-colors ${
                  selectedFolder === 'none'
                    ? 'bg-primary/20 border border-primary text-primary'
                    : 'bg-card border border-border hover:border-primary/50'
                }`}
                data-testid="filter-none"
              >
                <span>📁</span>
                <span>No Folder</span>
              </button>
              {folders.map((folder) => (
                <button
                  key={folder.id}
                  onClick={() => setSelectedFolder(folder.id)}
                  className={`px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition-colors ${
                    selectedFolder === folder.id
                      ? 'bg-primary/20 border border-primary text-primary'
                      : 'bg-card border border-border hover:border-primary/50'
                  }`}
                  data-testid={`filter-${folder.id}`}
                >
                  <Folder className="w-4 h-4" />
                  <span>{folder.name}</span>
                </button>
              ))}
            </div>
          </motion.div>

          {/* Results Count */}
          {!loading && (
            <p className="text-sm text-muted-foreground mb-6">
              {passwords.length} password{passwords.length !== 1 ? 's' : ''} found
              {search && ` matching "${search}"`}
            </p>
          )}

          {/* Password Grid/List */}
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full" />
            </div>
          ) : passwords.length > 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className={viewMode === 'grid' 
                ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'
                : 'space-y-4'
              }
            >
              <AnimatePresence mode="popLayout">
                {passwords.map((entry) => (
                  <PasswordCard
                    key={entry.id}
                    entry={entry}
                    onEdit={handleEdit}
                    onDelete={handleDelete}
                    onRotate={handleRotate}
                  />
                ))}
              </AnimatePresence>
            </motion.div>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-card border border-border/50 rounded-xl p-12 text-center"
            >
              <Key className="w-16 h-16 mx-auto mb-4 text-muted-foreground/30" />
              <h3 className="text-xl font-heading font-semibold mb-2">
                {search || selectedFolder !== 'all' ? 'No matches found' : 'No passwords yet'}
              </h3>
              <p className="text-muted-foreground mb-6">
                {search || selectedFolder !== 'all'
                  ? 'Try adjusting your search or filters'
                  : 'Start adding passwords to your vault'}
              </p>
              {!search && selectedFolder === 'all' && (
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => setShowModal(true)}
                  className="bg-primary text-primary-foreground py-3 px-6 rounded-lg font-medium inline-flex items-center gap-2 glow-primary"
                  data-testid="add-first-password-vault-btn"
                >
                  <Plus className="w-5 h-5" />
                  Add Your First Password
                </motion.button>
              )}
            </motion.div>
          )}
        </div>
      </main>

      <PasswordModal
        isOpen={showModal}
        onClose={handleModalClose}
        onSuccess={fetchData}
        editEntry={editEntry}
      />
    </div>
  );
}
