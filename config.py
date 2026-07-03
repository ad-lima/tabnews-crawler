import os
from datetime import timedelta
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

class Config:
    """Configuração base da aplicação"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Banco de Dados
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///tabnews_crawler.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.getenv('DB_POOL_SIZE', '10')),
        'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', '120')),
        'pool_pre_ping': True,
        'pool_timeout': int(os.getenv('DB_POOL_TIMEOUT', '30'))
    }
    
    # Redis
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
    REDIS_DB = int(os.getenv('REDIS_DB', '0'))
    REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', '')
    CACHE_TYPE = 'redis'
    CACHE_REDIS_URL = REDIS_URL
    CACHE_DEFAULT_TIMEOUT = int(os.getenv('CACHE_TIMEOUT', '300'))  # 5 minutos
    CACHE_KEY_PREFIX = os.getenv('CACHE_KEY_PREFIX', 'tabnews_crawler')
    CACHE_POSTS_TIMEOUT = int(os.getenv('CACHE_POSTS_TIMEOUT', '600'))  # 10 minutos
    CACHE_RANKING_TIMEOUT = int(os.getenv('CACHE_RANKING_TIMEOUT', '1800'))  # 30 minutos
    CACHE_STATS_TIMEOUT = int(os.getenv('CACHE_STATS_TIMEOUT', '900'))  # 15 minutos
    
    # Celery
    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL)
    CELERY_TASK_SERIALIZER = 'json'
    CELERY_RESULT_SERIALIZER = 'json'
    CELERY_ACCEPT_CONTENT = ['json']
    CELERY_TIMEZONE = 'UTC'
    CELERY_ENABLE_UTC = True
    
    # TabNews API (configurações originais mantidas)
    TABNEWS_BASE_URL = 'https://www.tabnews.com.br'
    TABNEWS_API_URL = 'https://www.tabnews.com.br/api/v1/contents'
    TABNEWS_REQUEST_TIMEOUT = int(os.getenv('TABNEWS_TIMEOUT', '30'))
    TABNEWS_RATE_LIMIT = int(os.getenv('TABNEWS_RATE_LIMIT', '10'))  # requests por segundo
    
    # Configurações de busca (mantidas)
    PITCH_TAG = 'PITCH'
    MAX_PAGES = int(os.getenv('CRAWLER_MAX_PAGES', '50'))
    POSTS_PER_PAGE = int(os.getenv('CRAWLER_POSTS_PER_PAGE', '30'))
    REQUEST_DELAY = int(os.getenv('REQUEST_DELAY', '1'))
    
    # Headers para requests (mantidos)
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    # Configurações de ranking (mantidas)
    RANKING_WEIGHTS = {
        'tabcoins': 0.4,
        'children_deep_count': 0.3,
        'published_at': 0.3
    }
    
    # Configurações de armazenamento (mantidas para compatibilidade)
    DATA_DIR = 'data'
    POSTS_FILE = 'pitch_posts.json'
    RANKING_FILE = 'ranking.json'
    CSV_FILE = 'pitch_posts.csv'
    
    # Crawler
    CRAWLER_INTERVAL_MINUTES = int(os.getenv('CRAWLER_INTERVAL', '30'))  # 30 minutos
    CRAWLER_RETRY_ATTEMPTS = int(os.getenv('CRAWLER_RETRY_ATTEMPTS', '3'))
    CRAWLER_RETRY_DELAY = int(os.getenv('CRAWLER_RETRY_DELAY', '5'))  # segundos
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/crawler.log')
    LOG_MAX_SIZE = int(os.getenv('LOG_MAX_SIZE', '10485760'))  # 10MB
    LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', '5'))
    
    # Monitoramento
    SENTRY_DSN = os.getenv('SENTRY_DSN')
    PROMETHEUS_PORT = int(os.getenv('PROMETHEUS_PORT', '8000'))
    HEALTH_CHECK_ENABLED = os.getenv('HEALTH_CHECK_ENABLED', 'True').lower() == 'true'
    
    # Alertas
    ALERT_EMAIL_ENABLED = os.getenv('ALERT_EMAIL_ENABLED', 'False').lower() == 'true'
    ALERT_EMAIL_SMTP_HOST = os.getenv('ALERT_EMAIL_SMTP_HOST')
    ALERT_EMAIL_SMTP_PORT = int(os.getenv('ALERT_EMAIL_SMTP_PORT', '587'))
    ALERT_EMAIL_USERNAME = os.getenv('ALERT_EMAIL_USERNAME')
    ALERT_EMAIL_PASSWORD = os.getenv('ALERT_EMAIL_PASSWORD')
    ALERT_EMAIL_FROM = os.getenv('ALERT_EMAIL_FROM')
    ALERT_EMAIL_TO = os.getenv('ALERT_EMAIL_TO', '').split(',')
    
    # Webhook para alertas
    ALERT_WEBHOOK_URL = os.getenv('ALERT_WEBHOOK_URL')
    ALERT_WEBHOOK_ENABLED = os.getenv('ALERT_WEBHOOK_ENABLED', 'False').lower() == 'true'
    
    # Performance
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', '16777216'))  # 16MB
    JSONIFY_PRETTYPRINT_REGULAR = DEBUG
    
    # Segurança
    SESSION_COOKIE_SECURE = not DEBUG
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    @staticmethod
    def init_app(app):
        """Inicializa configurações específicas da aplicação"""
        pass

class DevelopmentConfig(Config):
    """Configuração para desenvolvimento"""
    DEBUG = True
    LOG_LEVEL = 'DEBUG'
    CRAWLER_INTERVAL_MINUTES = 5  # Mais frequente em dev
    MAX_PAGES = 2  # Menos páginas em dev

class ProductionConfig(Config):
    """Configuração para produção"""
    DEBUG = False
    LOG_LEVEL = 'INFO'
    
    @classmethod
    def init_app(cls, app):
        Config.init_app(app)
        
        # Configurar Sentry em produção
        if cls.SENTRY_DSN:
            import sentry_sdk
            from sentry_sdk.integrations.flask import FlaskIntegration
            from sentry_sdk.integrations.celery import CeleryIntegration
            from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
            
            sentry_sdk.init(
                dsn=cls.SENTRY_DSN,
                integrations=[
                    FlaskIntegration(transaction_style='endpoint'),
                    CeleryIntegration(),
                    SqlalchemyIntegration()
                ],
                traces_sample_rate=0.1,
                environment='production'
            )

class TestingConfig(Config):
    """Configuração para testes"""
    TESTING = True
    DEBUG = True
    DATABASE_URL = os.getenv('TEST_DATABASE_URL', 'postgresql://localhost/tabnews_crawler_test')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    REDIS_URL = os.getenv('TEST_REDIS_URL', 'redis://localhost:6379/1')
    CACHE_REDIS_URL = REDIS_URL
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    CRAWLER_INTERVAL_MINUTES = 1
    MAX_PAGES = 1
    LOG_LEVEL = 'DEBUG'

# Mapeamento de configurações
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

def get_config():
    """Retorna a configuração baseada na variável de ambiente"""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])