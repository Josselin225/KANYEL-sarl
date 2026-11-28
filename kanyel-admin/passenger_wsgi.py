"""Point d'entrée pour Phusion Passenger (hébergement cPanel / Plesk).

Passenger charge ce fichier et cherche la variable `application`. On importe
directement l'application WSGI de Django (config/wsgi.py) : ce fichier ne doit
jamais s'importer lui-même, sous peine de boucle infinie (RecursionError).
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from config.wsgi import application  # noqa: E402,F401
