# 🚀 Quick Start - Déploiement en 5 minutes

Tout est prêt ! Suivez ces étapes pour être opérationnel immédiatement.

---

## ⚡ 5 Étapes = Déploiement Auto Configuré

### Étape 1 : Préparer votre serveur OVH (10 min)

Sur votre serveur OVH, exécutez **UNE FOIS** :

```bash
# Connectez-vous en SSH
ssh root@VOTRE_IP_OVH

# Installer Docker et les prérequis
apt update
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin certbot

# Créer le dossier de l'app
mkdir -p /var/www/lockpass
cd /var/www/lockpass

# Cloner votre repo (remplacer USERNAME)
git clone https://github.com/VOTRE_USERNAME/lockpass.git .

# Configurer SSL (Let's Encrypt)
certbot certonly --standalone -d lockpass.online -d www.lockpass.online

# Copier les certificats SSL
mkdir -p nginx/ssl
cp /etc/letsencrypt/live/lockpass.online/fullchain.pem nginx/ssl/
cp /etc/letsencrypt/live/lockpass.online/privkey.pem nginx/ssl/
```

### Étape 2 : Générer vos secrets (5 min)

Depuis un terminal Python local :

```python
# Générer JWT_SECRET (32 caractères minimum)
import secrets
print("JWT_SECRET=" + secrets.token_hex(32))

# Générer ENCRYPTION_KEY (Fernet)
from cryptography.fernet import Fernet
print("ENCRYPTION_KEY=" + Fernet.generate_key().decode())
```

**Copier les deux valeurs générées.**

### Étape 3 : Créer le fichier .env sur OVH (2 min)

Sur le serveur OVH :

```bash
cd /var/www/lockpass

# Créer .env avec vos secrets
cat > .env << 'EOF'
ENVIRONMENT=production
MONGO_URL=mongodb://mongodb:27017
DB_NAME=lockpass_db
JWT_SECRET=YOUR_JWT_SECRET_HERE_FROM_STEP_2
ENCRYPTION_KEY=YOUR_ENCRYPTION_KEY_HERE_FROM_STEP_2
CORS_ORIGINS=https://lockpass.online,https://www.lockpass.online
SENDGRID_API_KEY=optional-your-sendgrid-key
SENDER_EMAIL=noreply@lockpass.online
EOF

# Lancer l'app !
docker compose -f deployment/docker-compose.yml up -d --build
```

**Attendre 2-3 min que tout démarre.**

Vérifier :
```bash
docker compose ps
# Tous les services doivent être "Up"
```

### Étape 4 : Configurer GitHub Secrets (3 min)

1. Aller sur https://github.com/VOTRE_USERNAME/lockpass/settings/secrets/actions
2. Ajouter ces 5 secrets (New repository secret) :

| Nom | Valeur |
|-----|--------|
| `OVH_HOST` | Votre IP OVH (ex: `123.456.789.0`) |
| `OVH_USER` | `root` |
| `OVH_SSH_KEY` | Contenu de `~/.ssh/ovh_deploy` (voir ci-dessous) |
| `OVH_SSH_PORT` | `22` |
| `OVH_APP_DIR` | `/var/www/lockpass` |

**Pour `OVH_SSH_KEY` :**

Sur votre PC, générez la clé une fois :

```bash
# Générer une paire SSH (répondre "no passphrase" ou taper password)
ssh-keygen -t rsa -b 4096 -f ~/.ssh/ovh_deploy

# Afficher la clé privée (à copier dans GitHub)
cat ~/.ssh/ovh_deploy
```

Puis ajouter la clé publique sur le serveur OVH :

```bash
# Depuis votre PC
cat ~/.ssh/ovh_deploy.pub | ssh root@VOTRE_IP_OVH "cat >> ~/.ssh/authorized_keys"
```

### Étape 5 : Tester le déploiement automatique (2 min)

Sur votre PC local :

```bash
# Modifier un fichier (ou juste faire un commit vide)
git commit --allow-empty -m "Test deployment"

# Pousser sur main → GitHub Actions déclenche le déploiement !
git push origin main

# Voir les logs du déploiement
# Aller sur : https://github.com/VOTRE_USERNAME/lockpass/actions
```

✅ **C'est fait !** À partir de maintenant, chaque `git push origin main` redéploie automatiquement.

---

## 🔍 Où voir les mises à jour ?

### Pendant le déploiement (GitHub)

Cliquer sur le workflow "Deploy to OVH" dans l'onglet **Actions** de votre repo.

### Après le déploiement (Logs du serveur)

```bash
# SSH sur le serveur
ssh root@VOTRE_IP_OVH
cd /var/www/lockpass

# Voir les logs EN DIRECT
docker compose logs -f

# Voir l'état
docker compose ps

# Logs backend seulement
docker compose logs -f backend
```

### Vérifier que ça marche

```bash
# Tester l'API
curl https://lockpass.online/api/health
# Doit répondre : 200 OK

# Ouvrir dans le navigateur
https://lockpass.online
```

---

## 📋 Résumé des commandes (Copier-Coller)

### Sur le serveur OVH (une seule fois)
```bash
ssh root@VOTRE_IP_OVH
apt update && curl -fsSL https://get.docker.com | sh && apt install -y docker-compose-plugin certbot
mkdir -p /var/www/lockpass && cd /var/www/lockpass
git clone https://github.com/VOTRE_USERNAME/lockpass.git .
certbot certonly --standalone -d lockpass.online -d www.lockpass.online
mkdir -p nginx/ssl && cp /etc/letsencrypt/live/lockpass.online/*.pem nginx/ssl/
```

### Générer secrets (sur votre PC)
```python
import secrets; print("JWT=" + secrets.token_hex(32))
from cryptography.fernet import Fernet; print("ENC=" + Fernet.generate_key().decode())
```

### Créer .env sur OVH
```bash
cat > /var/www/lockpass/.env << 'EOF'
ENVIRONMENT=production
MONGO_URL=mongodb://mongodb:27017
DB_NAME=lockpass_db
JWT_SECRET=VOTRE_JWT_ICI
ENCRYPTION_KEY=VOTRE_ENCRYPTION_ICI
CORS_ORIGINS=https://lockpass.online
EOF
docker compose -f deployment/docker-compose.yml up -d --build
```

### Configurer GitHub Secrets
Aller sur : https://github.com/VOTRE_USERNAME/lockpass/settings/secrets/actions
Ajouter : OVH_HOST, OVH_USER, OVH_SSH_KEY, OVH_SSH_PORT, OVH_APP_DIR

---

## ✅ Checklist

- [ ] Serveur OVH configuré (Docker + Certbot)
- [ ] Secrets générés (JWT + ENCRYPTION)
- [ ] .env créé sur OVH
- [ ] App lancée : `docker compose ps` → tous "Up"
- [ ] GitHub Secrets configurés
- [ ] Test : `git push origin main` → déploiement déclenché
- [ ] Vérifier : https://lockpass.online fonctionne

---

**Besoin d'aide ?** Voir : [DEPLOY_OVH.md](./DEPLOY_OVH.md) pour le guide complet.
