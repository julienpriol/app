# 🚀 Déploiement Lockpass sur OVH - ÉTAPE PAR ÉTAPE

**Prérequis** : Vous avez DomaineOVH.online, un repo GitHub et SendGrid ✅

---

## 🔍 ÉTAPE 0 : TROUVER VOS INFOS OVH (2 min)

### 0.1 - Accédez à votre espace client OVH

1. Allez sur : **https://www.ovh.com/manager/web**
2. Connectez-vous avec vos identifiants OVH
3. Cliquez sur votre **pseudo** en haut à droite

---

### 0.2 - Trouvez votre serveur/VPS

Dans le menu de gauche :
- Cliquez sur **Serveurs** ou **Cloud** (selon votre offre)
- Cliquez sur votre serveur (exemple : `vps123456.ovh.net`)

---

### 0.3 - Récupérez votre IP

Dans la page de votre serveur, vous verrez :
- **IPv4** : `123.45.67.89` (c'est ce qu'on va utiliser)
- **IPv6** : `2001:41d0:...` (optionnel)
- **Accès SSH** : `root@123.45.67.89` (port 22 par défaut)

**Notez votre IP OVH** sur un papier ou bloc-notes ! ✅

---

### 0.4 - Trouvez le mot de passe SSH (si vous l'avez oublié)

1. Dans votre espace client OVH, allez dans **Gestion du serveur**
2. Cliquez sur **Réinitialiser le mot de passe root**
3. OVH vous envoie un email avec le nouveau mot de passe
4. Attendez 5-10 min avant de tester la connexion

---

### 0.5 - Testez votre connexion SSH AVANT de commencer

Sur votre PC, ouvrez **PowerShell** et lancez :

```powershell
ssh root@123.45.67.89
```

Tapez le mot de passe que vous avez reçu par email.

Si ça marche, vous êtes connecté ! ✅

Sinon, attendez que la réinitialisation du mot de passe soit complète.

Tapez `exit` pour quitter.

---

## ⚙️ ÉTAPE 1 : PRÉPARER VOTRE SERVEUR OVH (10 min)

### 1.1 - Connectez-vous à votre serveur OVH via SSH

Ouvrez **PowerShell** et lancez (remplacez l'IP par la vôtre) :

```powershell
ssh root@123.45.67.89
```

**Si votre IP est différente**, remplacez `123.45.67.89` par votre vraie IP OVH.

Vous êtes maintenant **connecté au serveur OVH** ✅

---

### 1.2 - Installer Docker et les outils nécessaires

Toujours dans SSH (vous êtes sur le serveur OVH), lancez cette commande UNE FOIS :

```bash
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin certbot git
```

**Attendez 2-3 min** (ça installe tout) ⏳

Vérifiez que Docker est installé :
```bash
docker --version
```

Vous devriez voir : `Docker version XX.XX.XX`

---

### 1.3 - Créer le dossier de l'app

```bash
mkdir -p /var/www/lockpass
cd /var/www/lockpass
```

---

### 1.4 - Cloner votre repo GitHub

```bash
git clone https://github.com/priol/lockpass.git .
```

**Si votre GitHub est différent**, remplacez `priol` par votre vrai username.

---

### 1.5 - Configurer SSL (Let's Encrypt) pour votre domaine

```bash
certbot certonly --standalone -d lockpass.online -d www.lockpass.online
```

Certbot va vous poser des questions :
- **Email** : Entrez votre email
- **Acceptez les conditions** : Tapez `Y`

Une fois fini, vérifiez les certificats :
```bash
ls -la /etc/letsencrypt/live/lockpass.online/
```

Vous devriez voir : `fullchain.pem` et `privkey.pem`

---

### 1.6 - Copier les certificats SSL au bon endroit

```bash
mkdir -p /var/www/lockpass/nginx/ssl
cp /etc/letsencrypt/live/lockpass.online/fullchain.pem /var/www/lockpass/nginx/ssl/
cp /etc/letsencrypt/live/lockpass.online/privkey.pem /var/www/lockpass/nginx/ssl/
ls -la /var/www/lockpass/nginx/ssl/
```

Vous devriez voir les deux fichiers `.pem` ✅

---

## 🔐 ÉTAPE 2 : GÉNÉRER VOS SECRETS (5 min)

### 2.1 - Ouvrez un terminal Python sur votre PC LOCAL

Ouvrez **PowerShell** sur votre PC (pas le SSH OVH) :

```powershell
python
```

Vous êtes maintenant dans la console Python.

---

### 2.2 - Générez JWT_SECRET

```python
import secrets
secret = secrets.token_hex(32)
print("JWT_SECRET=" + secret)
```

**Copie la valeur affichée** (exemple : `JWT_SECRET=a1b2c3d4...`)

---

### 2.3 - Générez ENCRYPTION_KEY

```python
from cryptography.fernet import Fernet
key = Fernet.generate_key().decode()
print("ENCRYPTION_KEY=" + key)
```

**Copie la valeur affichée** (exemple : `ENCRYPTION_KEY=Fernet...`)

---

### 2.4 - Quittez Python

```python
exit()
```

Vous avez maintenant 2 valeurs sauvegardées ✅

---

## 📝 ÉTAPE 3 : CRÉER LE FICHIER .env SUR OVH (2 min)

### 3.1 - Vous êtes toujours connecté en SSH à OVH ?

Si non, reconnectez-vous (utilisez l'IP de l'étape 0.3) :
```powershell
ssh root@123.45.67.89
cd /var/www/lockpass
```

---

### 3.2 - Créez le fichier .env

```bash
cat > .env << 'EOF'
ENVIRONMENT=production
MONGO_URL=mongodb://mongodb:27017
DB_NAME=lockpass_db
JWT_SECRET=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
ENCRYPTION_KEY=gAAAAABl0Hx8YxZv_NqKm9pL0Ow8RzQ0zB_nApP5qWs1234567890
CORS_ORIGINS=https://lockpass.online,https://www.lockpass.online
SENDGRID_API_KEY=SG.1a2b3c4d5e6f7g8h9i0j-Kl1m2n3o4p5q6r7s8t9u0v1w2x3y4z
SENDER_EMAIL=noreply@lockpass.online
EOF
```

**REMPLACEZ les 3 valeurs**: 
- `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6` → Votre JWT_SECRET de l'étape 2.2
- `gAAAAABl0Hx8YxZv_NqKm9pL0Ow8RzQ0zB_nApP5qWs1234567890` → Votre ENCRYPTION_KEY de l'étape 2.3
- `SG.1a2b3c4d5e6f7g8h9i0j-Kl1m2n3o4p5q6r7s8t9u0v1w2x3y4z` → Votre clé SendGrid

---

### 3.3 - Vérifiez que le .env est créé

```bash
cat .env
```

Vous devriez voir vos 8 lignes de configuration ✅

---

## 🐳 ÉTAPE 4 : LANCER L'APP AVEC DOCKER (3 min)

### 4.1 - Lancez Docker Compose

Toujours en SSH sur OVH, dans `/var/www/lockpass` :

```bash
docker compose -f deployment/docker-compose.yml up -d --build
```

**Attendez 2-3 min** que tout se télécharge et démarre ⏳

---

### 4.2 - Vérifiez que tout tourne

```bash
docker compose ps
```

Vous devriez voir 3 services en "Up" :
- `lockpass-backend` → Up
- `lockpass-frontend` → Up
- `lockpass-mongodb` → Up

---

### 4.3 - Vérifiez les logs

```bash
docker compose logs -f backend
```

Tapez `CTRL+C` pour quitter les logs. Vous devriez voir quelque chose comme :
```
INFO:     Uvicorn running on http://0.0.0.0:8001
```

---

## 🔑 ÉTAPE 5 : CONFIGURER GITHUB POUR AUTO-DÉPLOIEMENT (5 min)

### 5.1 - Sur votre PC, générez une clé SSH

Ouvrez **PowerShell** sur votre PC (pas SSH) :

```powershell
ssh-keygen -t rsa -b 4096 -f $env:USERPROFILE\.ssh\ovh_deploy -N ""
```

Appuyez sur **Entrée** si demandé.

---

### 5.2 - Affichchez votre clé PRIVÉE

```powershell
Get-Content $env:USERPROFILE\.ssh\ovh_deploy
```

**Copiez TOUT** (y compris `-----BEGIN RSA PRIVATE KEY-----` et `-----END RSA PRIVATE KEY-----`) ⚠️

---

### 5.3 - Ajoutez la clé publique sur le serveur OVH

```powershell
$pubKey = Get-Content $env:USERPROFILE\.ssh\ovh_deploy.pub
ssh root@123.45.67.89 "mkdir -p ~/.ssh && echo '$pubKey' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

**Remplacez `123.45.67.89`** par votre IP OVH.

Vérifiez que ça marche :
```powershell
ssh -i $env:USERPROFILE\.ssh\ovh_deploy root@123.45.67.89 "echo OK"
```

Vous devriez voir : `OK` ✅

---

### 5.4 - Allez sur GitHub pour ajouter les secrets

1. Allez sur : **https://github.com/priol/lockpass**
2. Cliquez sur **Settings**
3. Cliquez sur **Secrets and variables** → **Actions**
4. Cliquez sur **New repository secret** (5 fois)

**Remplacez `priol`** par votre vrai username GitHub.

---

### 5.5 - Ajoutez ces 5 secrets

| **Nom secret** | **Valeur** |
|---|---|
| `OVH_HOST` | `123.45.67.89` |
| `OVH_USER` | `root` |
| `OVH_SSH_KEY` | `-----BEGIN RSA PRIVATE KEY-----` ... `-----END RSA PRIVATE KEY-----` |
| `OVH_SSH_PORT` | `22` |
| `OVH_APP_DIR` | `/var/www/lockpass` |

**Exemple concret du secret `OVH_SSH_KEY`** (commence et finit comme ça) :
```
-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA2x3q8p9k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d
...
9x8y7z6a5b4c3d2e1f0g9h8i7j6k5l4m3n2o1p0
-----END RSA PRIVATE KEY-----
```

**Pour chaque secret** :
1. Cliquez **New repository secret**
2. Name : Tapez le nom (ex: `OVH_HOST`)
3. Secret : Collez la valeur
4. Cliquez **Add secret**

---

## ✅ ÉTAPE 6 : TESTER LE DÉPLOIEMENT (2 min)

### 6.1 - Faites un petit changement local

Sur votre PC, dans VS Code, ouvrez un fichier quelconque (ex: [README.md](README.md)) et ajoutez une ligne :

```markdown
# Test déploiement - 16 février 2026
```

---

### 6.2 - Poussez sur GitHub

```powershell
cd c:\Users\PRIOL\Lockpass_app\app
git add .
git commit -m "Test déploiement OVH"
git push origin main
```

---

### 6.3 - Regardez le déploiement

Allez sur : **https://github.com/priol/lockpass/actions**

**Remplacez `priol`** par votre username GitHub.

Vous verrez un workflow qui s'exécute. Attendez qu'il finisse (vert ✅ = OK, rouge ❌ = erreur)

---

## 🌐 ÉTAPE 7 : VÉRIFIER QUE C'EST EN LIGNE

### 7.1 - Accédez à votre site

Ouvrez un navigateur et allez sur :
```
https://lockpass.online
```

Si vous voyez votre app, c'est fait ! 🎉

---

### 7.2 - Vérifiez les logs sur OVH

Pour voir ce qui se passe en temps réel :

```powershell
ssh root@123.45.67.89
cd /var/www/lockpass
docker compose logs -f
```

**Remplacez `123.45.67.89`** par votre IP OVH.

Tapez `CTRL+C` pour quitter.

---

## 🆘 SI QUELQUE CHOSE CASSE

### Problème : "Permission denied (publickey)"

```bash
# Connectez-vous à OVH et vérifiez :
ssh root@123.45.67.89
cat ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
chmod 700 ~/.ssh
```

**Remplacez `123.45.67.89`** par votre IP OVH.

### Problème : "docker: command not found"

Docker n'a pas été installé en étape 1.2. Réexécutez :
```bash
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin
```

### Problème : "Cannot connect to lockpass.online"

Vérifier DNS :
```bash
nslookup lockpass.online
```

Devrait retourner votre IP OVH.

### Problème : "Certificate error"

Les certificats SSL ne sont pas au bon endroit. Vérifiez :
```bash
ls -la /var/www/lockpass/nginx/ssl/
```

Devrait avoir `fullchain.pem` et `privkey.pem` ✅

---

## ✨ C'est fini !

Votre app est maintenant en ligne sur **https://lockpass.online** 🎉

À chaque `git push origin main`, GitHub Actions déploiera automatiquement ! 🚀

---

**Questions** ? Demandez-moi, je suis là ! 💪
