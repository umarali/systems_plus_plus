# tasks/__init__.py
from .task import init_celery

celery = None

def init(app):
    global celery
    celery = init_celery(app)