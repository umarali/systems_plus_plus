from app import create_app
from ta_asks_p.task import init_celery

app, celery = create_app()
celery = init_celery(app)
