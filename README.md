# monsite

Blog de tutoriels écrit avec Django (application `blog`).

- Les tutoriels sont rangés en **catégories**, puis en **séries**.
- La page d'accueil liste les catégories. Une URL `/<slug>` affiche soit une catégorie (ses séries), soit un tutoriel (avec les autres tutoriels de sa série).
- Les visiteurs peuvent s'inscrire, se connecter et se déconnecter.
- Le contenu se rédige dans l'admin Django (`/admin/`), avec l'éditeur TinyMCE.

## Prérequis

- Python 3.13
- Django 5.2
- Une base PostgreSQL (pour l'exécution réelle ; les tests n'en ont pas besoin)

Les dépendances sont listées dans `requirements.txt` :

| Paquet | Pourquoi | Versions acceptées |
|---|---|---|
| `Django` | framework | `>=5.2,<5.3` |
| `django-tinymce` | éditeur du contenu des tutoriels (`tinymce` dans `INSTALLED_APPS`, widget de l'admin) | `>=5.0,<6` |
| `psycopg2-binary` | pilote PostgreSQL requis par `django.db.backends.postgresql` | `>=2.9,<3` |

## Arborescence

```
monsite/                   (racine du dépôt)
├── .gitignore
├── .env.example           modèle des variables d'environnement
├── README.md
├── requirements.txt       dépendances du site
├── requirements-prod.txt  dépendances + serveurs de production
├── manage.py
├── monsite/               projet Django : settings.py, settings_test.py, urls.py, asgi.py, wsgi.py
├── blog/                  application : modèles, vues, formulaires, templates, static, migrations, tests
└── exemples/panier/       exercice indépendant du site (voir son README.md)
```

## Installation

```bash
pip install -r requirements.txt
```

Pour la production, `requirements-prod.txt` reprend `requirements.txt` et ajoute des serveurs d'application : `gunicorn` (WSGI, non installé sous Windows), `uvicorn[standard]` et `daphne` (ASGI). Aucun n'est utilisé par le code : gardez celui qui correspond à votre déploiement.

```bash
pip install -r requirements-prod.txt
```

Puis définir les variables d'environnement ci-dessous et appliquer les migrations (voir d'abord la section sur la migration 0002) :

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

`DEBUG` vaut `False` dans `monsite/settings.py` et `ALLOWED_HOSTS` n'accepte que `127.0.0.1` et `localhost`.

## Variables d'environnement

`monsite/settings.py` lit ces variables avec `os.getenv` :

| Variable | Rôle |
|---|---|
| `SECRET_KEY` | clé secrète de Django |
| `DB_NAME` | nom de la base PostgreSQL |
| `DB_USER` | utilisateur PostgreSQL |
| `DB_PASSWORD` | mot de passe de cet utilisateur |
| `DB_HOST` | hôte du serveur PostgreSQL |
| `DB_PORT` | port du serveur PostgreSQL |

Le fichier `.env.example` liste ces variables. Copiez-le pour y noter vos valeurs :

```bash
cp .env.example .env
```

Le fichier `.env` est ignoré par Git (`.gitignore`). Attention : `settings.py` ne charge pas ce fichier lui-même. Les variables doivent être présentes dans l'environnement du processus qui lance Django.

## Lancer les tests

```bash
python manage.py test blog --settings=monsite.settings_test
```

`monsite/settings_test.py` reprend les réglages réels mais utilise une base SQLite en mémoire et une clé factice : aucune variable d'environnement ni PostgreSQL n'est nécessaire. La suite compte 24 tests.

`manage.py test` ne lance pas les tests de l'exercice `exemples/panier/`. Depuis la racine du dépôt :

```bash
python -m unittest discover -s exemples/panier -v
```

Cette suite compte 30 tests. Ne lancez pas `python -m unittest` sans `discover -s` depuis la racine : il ramasse `blog.tests` sans réglages Django et échoue.

## Avant d'appliquer la migration 0002

La migration `blog/migrations/0002_alter_tutorialcategory_category_slug_and_more.py` rend uniques `tutoriales_slug` (tutoriels) et `category_slug` (catégories).

Les tutoriels créés avec l'ancien slug par défaut `1` ont tous le même slug : `migrate` échouera tant que ces doublons existent. Vérifiez-les d'abord :

```bash
python manage.py shell -c "from django.db.models import Count; from blog.models import Tutoriales, TutorialCategory; print(list(Tutoriales.objects.values('tutoriales_slug').annotate(n=Count('id')).filter(n__gt=1))); print(list(TutorialCategory.objects.values('category_slug').annotate(n=Count('id')).filter(n__gt=1)))"
```

La commande affiche deux listes : les slugs de tutoriels en double, puis les slugs de catégories en double. Si une liste n'est pas vide, renommez les doublons (par exemple dans l'admin), puis lancez :

```bash
python manage.py migrate
```

## Changements de comportement

- **Déconnexion** : `/logout/` n'accepte plus que POST. Elle passe par le formulaire de la barre de navigation. Un GET renvoie 405 et ne déconnecte pas.
- **URL** : les pages sont `/login/`, `/register/` et `/logout/`, avec barre oblique finale.
- **Slug inconnu** : `/<slug>` renvoie une vraie erreur 404.
- **Admin** : le slug et la série d'un tutoriel (ainsi que la catégorie d'une série) n'ont plus de valeur par défaut. Il faut les renseigner.
