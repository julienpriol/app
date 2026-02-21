# 📁 Dossier Deployment

Ce dossier contient tous les fichiers nécessaires pour déployer LockInPass sur votre propre serveur OVH.

## 🚀 Démarrer MAINTENANT

**Lire d'abord** : [QUICKSTART.md](./QUICKSTART.md) (5 min)

## Fichiers inclus

| Fichier | Description |
|---------|-------------|
| **QUICKSTART.md** ⭐ | Guide rapide (5 min) - COMMENCER ICI |
| **DEPLOY_OVH.md** | Guide complet avec toutes les méthodes |
| **GITHUB_SECRETS_SETUP.md** | Comment configurer GitHub Actions |
| `.env.production.example` | Template des variables d'environnement |
| `docker-compose.yml` | Configuration Docker Compose |
| `Dockerfile.backend` | Image Docker pour FastAPI |
| `Dockerfile.frontend` | Image Docker pour React |
| `nginx.conf` | Configuration Nginx SSL + proxy API |
| `deploy.sh` | Script bash (alternative manuelle) |
| `setup-server.sh` | Script d'installation initiale du serveur |

---

## 📋 Flux de déploiement

```
1. Préparer serveur OVH (Docker, SSL)
   ↓
2. Générer secrets (JWT, ENCRYPTION)
   ↓
3. Créer .env sur serveur
   ↓
4. Configurer GitHub Secrets
   ↓
5. git push origin main → DÉPLOIEMENT AUTO ✅
```

---

## 🎯 3 Méthodes de déploiement

### Méthode 1 : Automatique (RECOMMANDÉE)
- ✅ Chaque `git push main` déclenche le déploiement
- ✅ Zéro interaction après configuration
- Voir : [QUICKSTART.md](./QUICKSTART.md)

### Méthode 2 : Manuel SSH
- Exécuter manuellement sur le serveur
- `docker compose up -d --build`
- Voir : [DEPLOY_OVH.md](./DEPLOY_OVH.md)

### Méthode 3 : Script déploiement
- Script `deploy.sh` (rsync + SSH)
- Ancienne méthode (non recommandée)
- Voir : [DEPLOY_OVH.md](./DEPLOY_OVH.md)

---

## 👀 Où voir les mises à jour ?

### GitHub Actions (déploiement en cours)
https://github.com/VOTRE_USERNAME/lockpass/actions

### Serveur OVH (logs en direct)
```bash
ssh root@VOTRE_IP_OVH
cd /var/www/lockpass
docker compose logs -f backend
```

Voir : [DEPLOY_OVH.md](./DEPLOY_OVH.md#-où-voir-les-mises-à-jour) pour plus de détails.

---

## ✅ Checklist rapide

- [ ] Prérequis : Git, Node.js, SSH, Python
- [ ] Lire : [QUICKSTART.md](./QUICKSTART.md)
- [ ] Serveur OVH : Docker + Certbot installés
- [ ] Secrets générés (JWT + ENCRYPTION)
- [ ] `.env` créé sur serveur
- [ ] GitHub Secrets configurés
- [ ] Test : `git push origin main`
- [ ] Vérifier : https://lockpass.online

---

## 🔗 Liens rapides

| Besoin | Aller à |
|--------|---------|
| **Commencer** | [QUICKSTART.md](./QUICKSTART.md) |
| **Guide complet** | [DEPLOY_OVH.md](./DEPLOY_OVH.md) |
| **GitHub Secrets** | [GITHUB_SECRETS_SETUP.md](./GITHUB_SECRETS_SETUP.md) |
| **Setup initial serveur** | Exécuter `bash -s < setup-server.sh` |
| **Variables d'env** | Copier et éditer [.env.production.example](./.env.production.example) |

---

## 🆘 Troubleshooting

### "docker: command not found"
```bash
curl -fsSL https://get.docker.com | sh
apt install docker-compose-plugin
```

### "SSH connection refused"
- Vérifier la clé SSH est ajoutée sur le serveur
- `cat ~/.ssh/ovh_deploy.pub | ssh root@VOTRE_IP "cat >> ~/.ssh/authorized_keys"`

### "Docker build fails"
```bash
# Nettoyer les images
docker system prune -f

# Rebuild
docker compose -f deployment/docker-compose.yml up -d --build
```

Voir [DEPLOY_OVH.md](./DEPLOY_OVH.md) pour plus de solutions.

---

## 📞 Support

Tous les fichiers ont des commentaires expliquant chaque section. Commencez par [QUICKSTART.md](./QUICKSTART.md) !
