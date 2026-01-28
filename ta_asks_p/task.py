from celery import Celery

def init_celery(app=None):
    celery = Celery(
        app.import_name,
        broker=app.config['CELERY_BROKER_URL'],
        backend=app.config['CELERY_RESULT_BACKEND'],
        include=app.config['CELERY_INCLUDE'],
    )

    celery.conf.update({
        'accept_content': app.config['CELERY_ACCEPT_CONTENT'],
        'task_serializer': app.config['CELERY_TASK_SERIALIZER'],
        'result_serializer': app.config['CELERY_RESULT_SERIALIZER'],
        'timezone': app.config['CELERY_TIMEZONE'],
    })

    return celery
