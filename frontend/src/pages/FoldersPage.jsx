import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Folder, Plus, Pencil, Trash2, Clock, Shield, MoreVertical } from 'lucide-react';
import { Sidebar } from '@/components/Sidebar';
import { FolderModal } from '@/components/FolderModal';
import { foldersAPI } from '@/lib/api';
import { toast } from 'sonner';

const iconMap = {
  folder: '📁',
  work: '💼',
  finance: '💳',
  social: '💬',
  shopping: '🛒',
  entertainment: '🎮',
  health: '🏥',
  travel: '✈️',
};

export function FoldersPage() {
  const [folders, setFolders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editFolder, setEditFolder] = useState(null);
  const [menuOpen, setMenuOpen] = useState(null);

  const fetchFolders = async () => {
    try {
      const response = await foldersAPI.getAll();
      setFolders(response.data);
    } catch (error) {
      toast.error('Failed to load folders');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFolders();
  }, []);

  const handleEdit = (folder) => {
    setEditFolder(folder);
    setShowModal(true);
    setMenuOpen(null);
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure? Passwords will be moved to "No folder".')) return;
    try {
      await foldersAPI.delete(id);
      toast.success('Folder deleted');
      fetchFolders();
    } catch (error) {
      toast.error('Failed to delete folder');
    }
    setMenuOpen(null);
  };

  const handleModalClose = () => {
    setShowModal(false);
    setEditFolder(null);
  };

  return (
    <div className="flex min-h-screen bg-background">
      <Sidebar />
      
      <main className="flex-1 p-6 lg:p-10">
        <div className="max-w-4xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-10 flex items-center justify-between"
          >
            <div>
              <h1 className="text-3xl md:text-4xl font-heading font-bold mb-2">Folders</h1>
              <p className="text-muted-foreground">Organize passwords with custom rotation settings</p>
            </div>
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setShowModal(true)}
              className="bg-primary text-primary-foreground py-3 px-6 rounded-lg font-medium flex items-center gap-2 glow-primary"
              data-testid="create-folder-btn"
            >
              <Plus className="w-5 h-5" />
              New Folder
            </motion.button>
          </motion.div>

          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full" />
            </div>
          ) : folders.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {folders.map((folder, i) => (
                <motion.div
                  key={folder.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="bg-card border border-border/50 rounded-xl p-6 hover:border-primary/50 transition-colors relative group"
                  data-testid={`folder-${folder.id}`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-4">
                      <span className="text-4xl">{iconMap[folder.icon] || '📁'}</span>
                      <div>
                        <h3 className="font-heading font-semibold text-lg">{folder.name}</h3>
                        <div className="flex items-center gap-4 mt-1 text-sm text-muted-foreground">
                          <span className="flex items-center gap-1">
                            <Clock className="w-4 h-4" />
                            {folder.rotation_days} days rotation
                          </span>
                          {folder.require_2fa_to_view && (
                            <span className="flex items-center gap-1 text-primary">
                              <Shield className="w-4 h-4" />
                              2FA Protected
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Menu */}
                    <div className="relative">
                      <button
                        onClick={() => setMenuOpen(menuOpen === folder.id ? null : folder.id)}
                        className="p-2 hover:bg-white/10 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity"
                        data-testid={`folder-menu-${folder.id}`}
                      >
                        <MoreVertical className="w-5 h-5" />
                      </button>
                      {menuOpen === folder.id && (
                        <div className="absolute right-0 top-full mt-1 bg-popover border border-border rounded-lg shadow-xl py-1 z-10 min-w-[120px]">
                          <button
                            onClick={() => handleEdit(folder)}
                            className="w-full px-4 py-2 text-left hover:bg-white/5 flex items-center gap-2 text-sm"
                            data-testid={`edit-folder-${folder.id}`}
                          >
                            <Pencil className="w-4 h-4" /> Edit
                          </button>
                          <button
                            onClick={() => handleDelete(folder.id)}
                            className="w-full px-4 py-2 text-left hover:bg-white/5 flex items-center gap-2 text-sm text-red-400"
                            data-testid={`delete-folder-${folder.id}`}
                          >
                            <Trash2 className="w-4 h-4" /> Delete
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-card border border-border/50 rounded-xl p-12 text-center"
            >
              <Folder className="w-16 h-16 mx-auto mb-4 text-muted-foreground/30" />
              <h3 className="text-xl font-heading font-semibold mb-2">No folders yet</h3>
              <p className="text-muted-foreground mb-6">Create folders to organize your passwords with custom rotation settings</p>
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setShowModal(true)}
                className="bg-primary text-primary-foreground py-3 px-6 rounded-lg font-medium inline-flex items-center gap-2 glow-primary"
                data-testid="create-first-folder-btn"
              >
                <Plus className="w-5 h-5" />
                Create Your First Folder
              </motion.button>
            </motion.div>
          )}
        </div>
      </main>

      <FolderModal
        isOpen={showModal}
        onClose={handleModalClose}
        onSuccess={fetchFolders}
        editFolder={editFolder}
      />
    </div>
  );
}
