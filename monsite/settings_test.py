# Reglages reserves aux TESTS automatiques -- ne jamais utiliser en production.
#
# Les reglages reels (monsite/settings.py) lisent SECRET_KEY et la base
# PostgreSQL (DB_*) depuis l'environnement. Sans ces variables, la commande
# `manage.py test` ne peut pas creer de base de test. Ce module reprend tous
# les reglages reels et remplace uniquement :
#   - DATABASES        -> SQLite en memoire (base jetable, rien n'est ecrit sur disque) ;
#   - SECRET_KEY       -> valeur factice, publique et sans valeur ;
#   - PASSWORD_HASHERS -> MD5 (rapide ; acceptable uniquement pour des tests).
#
# Lancer les tests :
#   python manage.py test blog --settings=monsite.settings_test -v 2

from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

SECRET_KEY = "cle-de-test-non-secrete"

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
