# 🔐 Configuration des Secrets GitHub pour Déploiement OVH

Ce guide vous montre comment configurer vos secrets GitHub pour un déploiement automatique sur OVH.

## 📝 Étape 1 : Générer votre clé SSH (si vous ne l'avez pas)

Sur votre PC local :

```bash
# Générer une paire SSH de 4096 bits
ssh-keygen -t rsa -b 4096 -f ~/.ssh/ovh_deploy -N ""

# Afficher la clé publique (à ajouter sur le serveur OVH)
cat ~/.ssh/ovh_deploy.pub

# Afficher la clé privée (à ajouter dans GitHub Secrets)
cat ~/.ssh/ovh_deploy
```

## 🖥️ Étape 2 : Configurer la clé SSH sur votre serveur OVH

Sur votre serveur OVH (via console/terminal) :

```bash
# Copier la clé publique générée à l'étape 1
mkdir -p ~/.ssh
echo "YOUR_PUBLIC_KEY_HERE" >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
chmod 700 ~/.ssh
```

Ou directement via SSH :

```bash
# Depuis votre PC
cat ~/.ssh/ovh_deploy.pub | ssh root@VOTRE_IP_OVH "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

## 🔑 Étape 3 : Ajouter les Secrets dans GitHub

1. Aller sur votre repository GitHub
2. Cliquer sur **Settings** → **Secrets and variables** → **Actions**
3. Cliquer sur **New repository secret** et ajouter chaque secret :

### Secret 1 : `OVH_HOST`
- **Valeur** : Votre IP OVH ou hostname (ex: `123.456.789.000`)
- **Description** : IP or hostname of your OVH server

### Secret 2 : `OVH_USER`
- **Valeur** : `root` (ou votre utilisateur SSH)
- **Description** : SSH user on OVH server

### Secret 3 : `OVH_SSH_KEY`
- **Valeur** : Le contenu complet de `~/.ssh/ovh_deploy` (clé PRIVÉE)
- ⚠️ **IMPORTANT** : Copier TOUT le fichier, y compris les lignes `-----BEGIN RSA PRIVATE KEY-----` et `-----END RSA PRIVATE KEY-----`
- **Description** : Private SSH key for deployment

### Secret 4 : `OVH_SSH_PORT` (OPTIONNEL)
- **Valeur** : `22` (port SSH par défaut, ou votre port custom)
- **Description** : SSH port (default 22)

### Secret 5 : `OVH_APP_DIR` (OPTIONNEL)
- **Valeur** : `/var/www/lockpass` (ou votre chemin custom)
- **Description** : Application directory on server

## ✅ Vérifier la configuration

Testez la connexion SSH avant le premier déploiement :

```bash
# Depuis votre PC
ssh -i ~/.ssh/ovh_deploy -p 22 root@VOTRE_IP_OVH "echo 'SSH connection OK'"
```

Vous devriez voir : `SSH connection OK`

## 🚀 Déploiement automatique

À partir de maintenant, chaque `git push origin main` déclenche :

1. ✅ Build du code sur GitHub Actions
2. ✅ SSH sur votre serveur OVH
3. ✅ Git pull du code
4. ✅ `docker compose up -d --build`
5. ✅ Health check

Voir les logs : **Actions** → Derniers runs → Cliquer sur le run

## 📋 Résumé des commandes (Windows PowerShell)

```powershell
# 1. Générer SSH
ssh-keygen -t rsa -b 4096 -f $env:USERPROFILE\.ssh\ovh_deploy -N ""

# 2. Afficher clé privée (copier tout)
Get-Content $env:USERPROFILE\.ssh\ovh_deploy

# 3. Afficher clé publique
Get-Content $env:USERPROFILE\.ssh\ovh_deploy.pub

# 4. Tester la connexion
ssh -i $env:USERPROFILE\.ssh\ovh_deploy -p 22 root@VOTRE_IP_OVH "echo OK"

# 5. Push sur main (déclenche déploiement)
git push origin main
```

## 🔍 Troubleshooting

### "Permission denied (publickey)"
- Vérifier que la clé publique est bien dans `~/.ssh/authorized_keys` sur OVH
- Vérifier les permissions : `chmod 600 ~/.ssh/authorized_keys`

### "docker: command not found"
- Docker n'est pas installé sur le serveur
- Exécuter [setup-server.sh](./setup-server.sh) :
  ```bash
  ssh root@VOTRE_IP_OVH "bash -s" < setup-server.sh
  ```

### Le déploiement échoue
- Voir les logs GitHub : https://github.com/VOTRE-USERNAME/lockpass/actions
- Voir les logs du serveur : `docker compose -f deployment/docker-compose.yml logs -f`
