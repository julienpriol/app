# 📁 Dossier Deployment

Ce dossier contient tous les fichiers nécessaires pour déployer LockInPass sur votre propre serveur (OVH, DigitalOcean, AWS, etc.).

## Fichiers inclus

| Fichier | Description |
|---------|-------------|
| `deploy.sh` | Script bash pour déployer via SSH |
| `docker-compose.yml` | Configuration Docker Compose |
| `Dockerfile.backend` | Image Docker pour le backend FastAPI |
| `Dockerfile.frontend` | Image Docker pour le frontend React |
| `nginx.conf` | Configuration Nginx avec proxy API et SSL |
| `DEPLOY_OVH.md` | Guide complet de déploiement |

## Utilisation rapide

### Option 1 : Docker (Recommandé)

```bash
# Copier les Dockerfiles aux bons endroits
cp deployment/Dockerfile.backend backend/Dockerfile
cp deployment/Dockerfile.frontend frontend/Dockerfile
cp deployment/nginx.conf frontend/nginx.conf

# Copier docker-compose.yml à la racine
cp deployment/docker-compose.yml .

# Lancer
docker compose up -d --build
```

### Option 2 : Script de déploiement

```bash
# 1. Configurer le script (modifier les variables)
nano deployment/deploy.sh

# 2. Rendre exécutable et lancer
chmod +x deployment/deploy.sh
./deployment/deploy.sh
```

## Configuration requise

Avant de déployer, créez un fichier `.env` sur votre serveur :

```env
JWT_SECRET=votre-cle-jwt-32-caracteres
ENCRYPTION_KEY=votre-cle-fernet
SENDGRID_API_KEY=votre-cle-sendgrid (optionnel)
```

Voir `DEPLOY_OVH.md` pour les instructions détaillées.
