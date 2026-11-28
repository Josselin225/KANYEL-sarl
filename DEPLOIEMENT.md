# Guide de déploiement — Site KANYEL SARL

Ce guide décrit l'installation du site sur un serveur Linux, en particulier
sur un hébergement **cPanel avec Phusion Passenger** (environnement constaté
lors de la mise en production de novembre 2026).

## 1. Contenu du projet

| Dossier / fichier | Rôle |
|---|---|
| `kanyel-site/` | Site public + panneau d'administration (Next.js 16, Node.js) |
| `kanyel-admin/` | API backend (Django + Django REST Framework, SQLite) |
| `kanyel-admin/passenger_wsgi.py` | Point d'entrée de l'API pour Passenger |
| `kanyel-admin/media/` | Images du site (livrées dans l'archive) |
| `kanyel-admin/donnees_initiales/contenu_initial.json` | Contenu du site (livré dans l'archive) |

L'archive **ne contient volontairement aucun secret ni donnée personnelle** :
pas de fichier `.env`, pas de base de données, pas de compte administrateur.

## 2. Versions validées

| Composant | Production (validé) | Développement |
|---|---|---|
| Python | **3.11** | 3.14 |
| Django | **5.2 LTS** (support jusqu'en avril 2028) | 6.1 |
| Node.js | 20.9 ou plus | 22 |

La suite de tests automatisés (section 7) passe à l'identique sur les deux
combinaisons. `requirements.txt` accepte Django 5.2 à 6.1.

## 3. Permissions des fichiers (après extraction de l'archive)

Une archive créée sous Windows ne conserve pas les droits Unix. Après
extraction, normaliser :

```bash
cd ~/chemin/vers/KANYEL
find . -type d -exec chmod 755 {} \;
find . -type f -exec chmod 644 {} \;
```

## 4. Backend (`kanyel-admin`)

```bash
cd kanyel-admin
python3.11 -m venv venv          # ou l'environnement créé par « Setup Python App » de cPanel
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
nano .env                        # voir le tableau ci-dessous
chmod 600 .env

python manage.py migrate
python manage.py loaddata donnees_initiales/contenu_initial.json
python manage.py createsuperuser
python manage.py check --deploy  # doit afficher « no issues »
python manage.py test content    # doit afficher « OK »
```

### Passenger (cPanel → « Setup Python App »)

- **Application root** : `kanyel-admin`
- **Application startup file** : `passenger_wsgi.py`
- **Application entry point** : `application`

`passenger_wsgi.py` est fourni : il importe directement `config.wsgi`. Ne pas le
remplacer par le fichier généré par cPanel (qui peut provoquer une boucle
`RecursionError`).

### Variables du fichier `.env`

| Variable | Valeur |
|---|---|
| `DJANGO_SECRET_KEY` | Clé longue et aléatoire, unique à ce serveur : `python -c "import secrets; print(secrets.token_urlsafe(60))"` |
| `DJANGO_DEBUG` | `False` (obligatoire en production) |
| `DJANGO_ALLOWED_HOSTS` | Domaine de l'API, ex. `api.kanyelsarl.com` |
| `CORS_ALLOWED_ORIGINS` | Adresse(s) du site, ex. `https://www.kanyelsarl.com,https://kanyelsarl.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://api.kanyelsarl.com` |
| `DJANGO_NUM_PROXIES` | `1` derrière un proxy (Apache/LiteSpeed/nginx), pour que la limitation des tentatives voie la vraie IP |
| `EMAIL_*` | Compte d'envoi des notifications (facultatif) |
| `BACKUP_ENCRYPTION_KEY` | `python -c "from content.backup_crypto import generate_key; print(generate_key())"` — **en garder une copie hors du serveur** |

## 5. Site (`kanyel-site`)

```bash
cd kanyel-site
cp .env.example .env.local
nano .env.local      # NEXT_PUBLIC_API_URL=https://api.kanyelsarl.com
                     # NEXT_PUBLIC_SITE_URL=https://www.kanyelsarl.com
npm ci               # installe aussi TypeScript et Tailwind, nécessaires au build
npm run build:serveur
npm start -- -p 3000
```

`npm run build:serveur` est prévu pour l'hébergement mutualisé :
- compilation avec **Webpack** (Turbopack exige GLIBC 2.29, absente de certains serveurs) ;
- **un seul worker** de génération (`NEXT_BUILD_CPUS=1`), pour respecter le quota de processus (erreur `EAGAIN`).

Sur un serveur dédié, `npm run build` (Turbopack, tous les cœurs) est plus rapide.

⚠️ `NEXT_PUBLIC_API_URL` est intégré au moment du build : en cas de changement,
relancer le build.

## 6. Pare-feu applicatif et connexion administrateur

Les pare-feux applicatifs des hébergeurs (ModSecurity, Imunify360…) peuvent
intercepter le formulaire de connexion (requête `POST` contenant un mot de
passe) et répondre par une redirection **HTTP 307**. Cette réponse ne vient pas
de Django : elle ne porte donc pas les en-têtes CORS, et le navigateur bloque la
connexion.

**Correction recommandée :** une exception ciblée, et non une désactivation
globale du pare-feu :

- domaine : `api.kanyelsarl.com` (ou le domaine réel de l'API) ;
- chemins : `/api/auth/login/`, `/api/auth/logout/`, `/api/auth/change-password/` ;
- méthodes : `POST` et `OPTIONS`.

L'API se protège elle-même contre les attaques par force brute : 5 tentatives de
connexion par heure et par adresse IP, mots de passe hachés, sessions expirant
après 14 jours.

Vérification (doit renvoyer `400` avec un JSON, et non `307`) :

```bash
curl -i -X POST https://api.kanyelsarl.com/api/auth/login/ \
     -H "Origin: https://www.kanyelsarl.com" -H "Content-Type: application/json" \
     -d '{"username":"test","password":"test"}'
```

## 7. Recette après installation

### Tests automatisés (21 tests)

```bash
cd kanyel-admin && source venv/bin/activate
python manage.py test content
```

Ils vérifient : santé de l'API, contenus publics, connexion / déconnexion,
jetons hachés, rôles (administrateur / accueil), politique de mot de passe,
protection des CV, rejet des fichiers dangereux, formulaires et chiffrement des
sauvegardes.

### Contrôles en ligne

| Contrôle | Commande / action | Résultat attendu |
|---|---|---|
| Santé de l'API | `curl https://api.kanyelsarl.com/api/health/` | `{"status":"ok","database":true}` |
| CV non publics | `curl -I https://api.kanyelsarl.com/media/applications/cv/x.pdf` | `401` ou `404`, jamais `200` |
| Images publiques | ouvrir une image de réalisation | s'affiche |
| Connexion admin | `https://www.kanyelsarl.com/fr/admin` | connexion réussie |
| Formulaires | contact, devis, candidature (avec un PDF), demande de visite | message de confirmation + élément visible dans l'admin |
| Langues | bouton FR / EN (ordinateur et téléphone) | bascule de langue |
| Affichage | téléphone, tablette, ordinateur (1024 à 1920 px) | aucun défilement horizontal |

⚠️ **CV et lettres de motivation** : le dossier `media/applications/` ne doit
jamais être servi directement par Apache/LiteSpeed. Si le serveur web sert le
dossier `media/` en direct, ajouter le fichier `media/applications/.htaccess`
contenant `Require all denied` ; Django continue de servir ces fichiers aux
seuls administrateurs connectés.

`/api/health/` peut servir de sonde de supervision (renvoie `503` si la base
ne répond plus).

## 8. Tâches planifiées (cron)

```cron
# Sauvegarde chiffrée quotidienne (base + images), conservée 30 jours
0 2 * * *  cd /chemin/vers/kanyel-admin && venv/bin/python manage.py backup_data
# Récapitulatif hebdomadaire par e-mail, le lundi à 8 h
0 8 * * 1  cd /chemin/vers/kanyel-admin && venv/bin/python manage.py send_weekly_digest >> logs/weekly_digest.log 2>&1
```

Restaurer une sauvegarde (test conseillé une fois après l'installation) :

```bash
python manage.py decrypt_backup backups/kanyel-backup-<date>.zip.enc
```

Copier régulièrement le dossier `backups/` hors du serveur.

## 9. Mettre à jour le site

1. Remplacer les fichiers modifiés (ou `git pull` si le dépôt est partagé).
2. Backend : `pip install -r requirements.txt`, `python manage.py migrate`, puis redémarrer l'application Python (cPanel ou `touch tmp/restart.txt`).
3. Site : `npm ci`, `npm run build:serveur`, puis redémarrer le processus Node.
