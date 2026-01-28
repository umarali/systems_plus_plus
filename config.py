import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask config
    SECRET_KEY = os.getenv('SECRET_KEY', os.urandom(24))
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    PORT = int(os.getenv('PORT', 5050))
    
    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'strategic_planner.db')
    
    # JWT config
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', os.urandom(24))
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    CELERY_BROKER_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
    CELERY_RESULT_BACKEND = os.getenv("REDIS_URL", "redis://localhost:6379")
    CELERY_IMPORTS = ("tasks.generate",)

    # Must use the legacy setting names below too:
    CELERY_INCLUDE = CELERY_IMPORTS
    CELERY_ACCEPT_CONTENT = ['json']
    CELERY_TASK_SERIALIZER = 'json'
    CELERY_RESULT_SERIALIZER = 'json'
    CELERY_TIMEZONE = 'UTC'
    
    # CORS
    ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5050")
    
    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")