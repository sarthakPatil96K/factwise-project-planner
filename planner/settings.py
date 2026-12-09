from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = 'factwise-assessment-local-development-key'
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '[::1]']
ROOT_URLCONF = 'planner.urls'
INSTALLED_APPS = []
MIDDLEWARE = []
TEMPLATES = []
WSGI_APPLICATION = 'planner.wsgi.application'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
