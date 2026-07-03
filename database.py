import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from models import db, Post, Ranking, CrawlerLog, CrawlerStats
from sqlalchemy import create_engine, text
from loguru import logger
import redis
from datetime import datetime, date

class DatabaseManager:
    """Gerenciador de banco de dados"""
    
    def __init__(self, app=None):
        self.app = app
        self.db = db
        self.migrate = None
        self.redis_client = None
        
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Inicializa o banco de dados com a aplicação Flask"""
        self.app = app
        
        # Configurações do banco
        database_url = os.getenv('DATABASE_URL', 'sqlite:///tabnews_crawler.db')
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
            # Neon tem limite de conexões por plano — manter pool pequeno
            # Free tier: máx ~20 conexões; pooler recomendado para serverless
            'pool_size': 3,
            'max_overflow': 2,
            'pool_recycle': 60,   # Neon suspende computes ociosos após 5min
            'pool_pre_ping': True
        }
        
        # Inicializar extensões
        self.db.init_app(app)
        self.migrate = Migrate(app, self.db)
        
        # Configurar Redis
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        try:
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            self.redis_client.ping()
            logger.info(f"Redis conectado: {redis_url}")
        except Exception as e:
            logger.warning(f"Redis não disponível: {e}")
            self.redis_client = None
    
    def create_tables(self):
        """Cria todas as tabelas"""
        try:
            with self.app.app_context():
                self.db.create_all()
                logger.info("Tabelas criadas com sucesso")
        except Exception as e:
            import traceback
            logger.error(f"Erro ao criar tabelas: {e}")
            logger.error(f"Traceback completo: {traceback.format_exc()}")
            raise
    
    def save_post(self, post_data):
        """Salva ou atualiza um post"""
        try:
            post = Post.query.filter_by(id=post_data['id']).first()
            
            if post:
                # Atualizar post existente
                for key, value in post_data.items():
                    if hasattr(post, key):
                        setattr(post, key, value)
                post.last_updated = datetime.utcnow()
                action = 'updated'
            else:
                # Criar novo post
                post = Post(**post_data)
                post.crawled_at = datetime.utcnow()
                post.last_updated = datetime.utcnow()
                self.db.session.add(post)
                action = 'created'
            
            self.db.session.commit()
            logger.info(f"Post {action}: {post.id}")
            
            # Invalidar cache
            self._invalidate_cache(['posts', 'stats', 'ranking'])
            
            return post, action
            
        except Exception as e:
            self.db.session.rollback()
            logger.error(f"Erro ao salvar post {post_data.get('id', 'unknown')}: {e}")
            raise
    
    def save_ranking(self, ranking_data, ranking_type='general'):
        """Salva ranking calculado"""
        try:
            # Limpar ranking anterior do mesmo tipo
            Ranking.query.filter_by(ranking_type=ranking_type).delete()
            
            # Salvar novo ranking
            for position, item in enumerate(ranking_data, 1):
                ranking = Ranking(
                    post_id=item['id'],
                    score=item['score'],
                    position=position,
                    ranking_type=ranking_type,
                    calculated_at=datetime.utcnow()
                )
                self.db.session.add(ranking)
            
            self.db.session.commit()
            logger.info(f"Ranking {ranking_type} salvo: {len(ranking_data)} itens")
            
            # Invalidar cache
            self._invalidate_cache(['ranking'])
            
        except Exception as e:
            self.db.session.rollback()
            logger.error(f"Erro ao salvar ranking: {e}")
            raise
    
    def log_crawler_execution(self, level, message, module='crawler', **kwargs):
        """Registra log do crawler"""
        try:
            log = CrawlerLog(
                level=level.upper(),
                message=message,
                module=module,
                posts_processed=kwargs.get('posts_processed', 0),
                execution_time=kwargs.get('execution_time'),
                error_details=kwargs.get('error_details')
            )
            self.db.session.add(log)
            self.db.session.commit()
            
        except Exception as e:
            self.db.session.rollback()
            logger.error(f"Erro ao salvar log: {e}")
    
    def update_daily_stats(self, stats_data):
        """Atualiza estatísticas diárias"""
        try:
            today = date.today()
            stats = CrawlerStats.query.filter_by(date=today).first()
            
            if stats:
                # Atualizar estatísticas existentes
                for key, value in stats_data.items():
                    if hasattr(stats, key):
                        setattr(stats, key, value)
            else:
                # Criar novas estatísticas
                stats = CrawlerStats(date=today, **stats_data)
                self.db.session.add(stats)
            
            self.db.session.commit()
            logger.info(f"Estatísticas atualizadas para {today}")
            
            # Invalidar cache
            self._invalidate_cache(['stats'])
            
        except Exception as e:
            self.db.session.rollback()
            logger.error(f"Erro ao atualizar estatísticas: {e}")
            raise
    
    def get_posts(self, limit=None, offset=0, order_by='published_at'):
        """Recupera posts com cache"""
        cache_key = f"posts:{limit}:{offset}:{order_by}"
        
        # Tentar cache primeiro
        if self.redis_client:
            try:
                cached = self.redis_client.get(cache_key)
                if cached:
                    import json
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Erro no cache: {e}")
        
        # Buscar no banco
        query = Post.query.filter_by(is_pitch=True)
        
        if order_by == 'tabcoins':
            query = query.order_by(Post.tabcoins.desc())
        elif order_by == 'comments':
            query = query.order_by(Post.children_deep_count.desc())
        else:
            query = query.order_by(Post.published_at.desc())
        
        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)
        
        posts = query.all()
        result = [post.to_dict() for post in posts]
        
        # Salvar no cache por 5 minutos
        if self.redis_client:
            try:
                import json
                self.redis_client.setex(cache_key, 300, json.dumps(result))
            except Exception as e:
                logger.warning(f"Erro ao salvar cache: {e}")
        
        return result
    
    def get_ranking(self, ranking_type='general', limit=50):
        """Recupera ranking com cache"""
        cache_key = f"ranking:{ranking_type}:{limit}"
        
        # Tentar cache primeiro
        if self.redis_client:
            try:
                cached = self.redis_client.get(cache_key)
                if cached:
                    import json
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Erro no cache: {e}")
        
        # Buscar no banco
        rankings = (Ranking.query
                   .filter_by(ranking_type=ranking_type)
                   .order_by(Ranking.position)
                   .limit(limit)
                   .all())
        
        result = [ranking.to_dict() for ranking in rankings]
        
        # Salvar no cache por 10 minutos
        if self.redis_client:
            try:
                import json
                self.redis_client.setex(cache_key, 600, json.dumps(result))
            except Exception as e:
                logger.warning(f"Erro ao salvar cache: {e}")
        
        return result
    
    def get_stats(self):
        """Recupera estatísticas com cache"""
        cache_key = "stats:general"
        
        # Tentar cache primeiro
        if self.redis_client:
            try:
                cached = self.redis_client.get(cache_key)
                if cached:
                    import json
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Erro no cache: {e}")
        
        # Calcular estatísticas
        total_posts = Post.query.filter_by(is_pitch=True).count()
        total_tabcoins = self.db.session.query(self.db.func.sum(Post.tabcoins)).scalar() or 0
        total_comments = self.db.session.query(self.db.func.sum(Post.children_deep_count)).scalar() or 0
        avg_tabcoins = self.db.session.query(self.db.func.avg(Post.tabcoins)).scalar() or 0
        
        # Últimas estatísticas diárias
        latest_stats = CrawlerStats.query.order_by(CrawlerStats.date.desc()).first()
        
        result = {
            'total_posts': total_posts,
            'total_tabcoins': int(total_tabcoins),
            'total_comments': int(total_comments),
            'avg_tabcoins': round(float(avg_tabcoins), 2),
            'last_update': latest_stats.date.isoformat() if latest_stats else None,
            'daily_stats': latest_stats.to_dict() if latest_stats else None
        }
        
        # Salvar no cache por 5 minutos
        if self.redis_client:
            try:
                import json
                self.redis_client.setex(cache_key, 300, json.dumps(result))
            except Exception as e:
                logger.warning(f"Erro ao salvar cache: {e}")
        
        return result
    
    def _invalidate_cache(self, patterns):
        """Invalida cache por padrões"""
        if not self.redis_client:
            return
        
        try:
            for pattern in patterns:
                keys = self.redis_client.keys(f"{pattern}:*")
                if keys:
                    self.redis_client.delete(*keys)
                    logger.debug(f"Cache invalidado: {pattern}")
        except Exception as e:
            logger.warning(f"Erro ao invalidar cache: {e}")
    
    def health_check(self):
        """Verifica saúde do banco de dados"""
        try:
            # Testar conexão com banco
            self.db.session.execute(text('SELECT 1'))
            db_status = 'healthy'
        except Exception as e:
            db_status = f'error: {str(e)}'
        
        # Testar Redis
        redis_status = 'not_configured'
        if self.redis_client:
            try:
                self.redis_client.ping()
                redis_status = 'healthy'
            except Exception as e:
                redis_status = f'error: {str(e)}'
        
        return {
            'database': db_status,
            'redis': redis_status,
            'timestamp': datetime.utcnow().isoformat()
        }

# Instância global
db_manager = DatabaseManager()