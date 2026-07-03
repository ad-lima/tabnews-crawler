from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy import Index
import uuid
import hashlib

db = SQLAlchemy()

class Post(db.Model):
    """Modelo para armazenar posts do TabNews"""
    __tablename__ = 'posts'
    
    id = db.Column(db.String(50), primary_key=True)  # ID do TabNews
    title = db.Column(db.Text, nullable=False)
    body = db.Column(db.Text)
    owner_username = db.Column(db.String(100), nullable=False)
    owner_id = db.Column(db.String(50))
    status = db.Column(db.String(20), default='published')
    source_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False)
    published_at = db.Column(db.DateTime)
    deleted_at = db.Column(db.DateTime)
    tabcoins = db.Column(db.Integer, default=0)
    children_deep_count = db.Column(db.Integer, default=0)
    
    # Campos específicos do crawler
    crawled_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_pitch = db.Column(db.Boolean, default=True)
    
    # Índices para performance
    __table_args__ = (
        Index('idx_posts_published_at', 'published_at'),
        Index('idx_posts_tabcoins', 'tabcoins'),
        Index('idx_posts_owner', 'owner_username'),
        Index('idx_posts_crawled_at', 'crawled_at'),
    )
    
    @property
    def url(self):
        """Gera URL do post no TabNews"""
        return f"https://www.tabnews.com.br/{self.owner_username}/{self.id}"
    
    def to_dict(self):
        """Converte o post para dicionário"""
        return {
            'id': self.id,
            'title': self.title,
            'body': self.body,
            'owner_username': self.owner_username,
            'owner_id': self.owner_id,
            'status': self.status,
            'source_url': self.source_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None,
            'tabcoins': self.tabcoins,
            'children_deep_count': self.children_deep_count,
            'crawled_at': self.crawled_at.isoformat() if self.crawled_at else None,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'is_pitch': self.is_pitch,
            'url': self.url
        }

class Subscriber(db.Model):
    """Modelo para assinantes da newsletter"""
    __tablename__ = 'subscribers'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=False)  # Confirmado por email
    confirmation_token = db.Column(db.String(100), unique=True)
    unsubscribe_token = db.Column(db.String(100), unique=True)
    subscribed_at = db.Column(db.DateTime, default=datetime.utcnow)
    confirmed_at = db.Column(db.DateTime)
    unsubscribed_at = db.Column(db.DateTime)
    last_email_sent = db.Column(db.DateTime)
    
    # Preferências
    frequency = db.Column(db.String(20), default='weekly')  # weekly, monthly
    categories = db.Column(db.Text)  # JSON com categorias de interesse
    
    # Índices
    __table_args__ = (
        Index('idx_subscribers_email', 'email'),
        Index('idx_subscribers_active', 'is_active'),
        Index('idx_subscribers_confirmation', 'confirmation_token'),
        Index('idx_subscribers_unsubscribe', 'unsubscribe_token'),
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.confirmation_token:
            self.confirmation_token = self.generate_token()
        if not self.unsubscribe_token:
            self.unsubscribe_token = self.generate_token()
    
    @staticmethod
    def generate_token():
        """Gera token único para confirmação/descadastro"""
        return hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()[:32]
    
    def confirm_subscription(self):
        """Confirma a inscrição do assinante"""
        self.is_active = True
        self.confirmed_at = datetime.utcnow()
        self.confirmation_token = None  # Remove token após confirmação
    
    def unsubscribe(self):
        """Cancela a inscrição do assinante"""
        self.is_active = False
        self.unsubscribed_at = datetime.utcnow()
    
    def to_dict(self):
        """Converte assinante para dicionário"""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'is_active': self.is_active,
            'subscribed_at': self.subscribed_at.isoformat() if self.subscribed_at else None,
            'confirmed_at': self.confirmed_at.isoformat() if self.confirmed_at else None,
            'frequency': self.frequency,
            'last_email_sent': self.last_email_sent.isoformat() if self.last_email_sent else None
        }

class Newsletter(db.Model):
    """Modelo para newsletters enviadas"""
    __tablename__ = 'newsletters'
    
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(255), nullable=False)
    content_html = db.Column(db.Text, nullable=False)
    content_text = db.Column(db.Text)
    
    # Dados do período da newsletter
    period_start = db.Column(db.DateTime, nullable=False)
    period_end = db.Column(db.DateTime, nullable=False)
    
    # Status do envio
    status = db.Column(db.String(20), default='draft')  # draft, sending, sent, failed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)
    
    # Estatísticas
    total_subscribers = db.Column(db.Integer, default=0)
    emails_sent = db.Column(db.Integer, default=0)
    emails_failed = db.Column(db.Integer, default=0)
    
    # Dados compilados da newsletter
    top_posts_count = db.Column(db.Integer, default=0)
    trending_topics = db.Column(db.Text)  # JSON
    weekly_stats = db.Column(db.Text)  # JSON com estatísticas da semana
    
    # Índices
    __table_args__ = (
        Index('idx_newsletters_status', 'status'),
        Index('idx_newsletters_sent_at', 'sent_at'),
        Index('idx_newsletters_period', 'period_start', 'period_end'),
    )
    
    def to_dict(self):
        """Converte newsletter para dicionário"""
        return {
            'id': self.id,
            'subject': self.subject,
            'period_start': self.period_start.isoformat() if self.period_start else None,
            'period_end': self.period_end.isoformat() if self.period_end else None,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'total_subscribers': self.total_subscribers,
            'emails_sent': self.emails_sent,
            'emails_failed': self.emails_failed,
            'top_posts_count': self.top_posts_count
        }

class NewsletterAnalytics(db.Model):
    """Modelo para analytics da newsletter"""
    __tablename__ = 'newsletter_analytics'
    
    id = db.Column(db.Integer, primary_key=True)
    newsletter_id = db.Column(db.Integer, db.ForeignKey('newsletters.id'), nullable=False)
    subscriber_id = db.Column(db.Integer, db.ForeignKey('subscribers.id'), nullable=False)
    
    # Tracking de eventos
    email_sent = db.Column(db.Boolean, default=False)
    email_opened = db.Column(db.Boolean, default=False)
    email_clicked = db.Column(db.Boolean, default=False)
    email_bounced = db.Column(db.Boolean, default=False)
    email_complained = db.Column(db.Boolean, default=False)
    
    # Timestamps
    sent_at = db.Column(db.DateTime)
    opened_at = db.Column(db.DateTime)
    first_click_at = db.Column(db.DateTime)
    last_click_at = db.Column(db.DateTime)
    
    # Dados adicionais
    click_count = db.Column(db.Integer, default=0)
    user_agent = db.Column(db.String(500))
    ip_address = db.Column(db.String(45))  # IPv6 compatible
    
    # Relacionamentos
    newsletter = db.relationship('Newsletter', backref='analytics')
    subscriber = db.relationship('Subscriber', backref='analytics')
    
    # Índices
    __table_args__ = (
        Index('idx_analytics_newsletter', 'newsletter_id'),
        Index('idx_analytics_subscriber', 'subscriber_id'),
        Index('idx_analytics_opened', 'email_opened'),
        Index('idx_analytics_clicked', 'email_clicked'),
        Index('idx_analytics_sent_at', 'sent_at'),
    )
    
    def track_open(self, user_agent=None, ip_address=None):
        """Registra abertura do email"""
        if not self.email_opened:
            self.email_opened = True
            self.opened_at = datetime.utcnow()
            if user_agent:
                self.user_agent = user_agent
            if ip_address:
                self.ip_address = ip_address
    
    def track_click(self, user_agent=None, ip_address=None):
        """Registra clique no email"""
        if not self.email_clicked:
            self.email_clicked = True
            self.first_click_at = datetime.utcnow()
        
        self.last_click_at = datetime.utcnow()
        self.click_count += 1
        
        if user_agent:
            self.user_agent = user_agent
        if ip_address:
            self.ip_address = ip_address
    
    def to_dict(self):
        """Converte analytics para dicionário"""
        return {
            'id': self.id,
            'newsletter_id': self.newsletter_id,
            'subscriber_id': self.subscriber_id,
            'email_sent': self.email_sent,
            'email_opened': self.email_opened,
            'email_clicked': self.email_clicked,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'opened_at': self.opened_at.isoformat() if self.opened_at else None,
            'click_count': self.click_count
        }

class Ranking(db.Model):
    """Modelo para armazenar rankings calculados"""
    __tablename__ = 'rankings'
    
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.String(50), db.ForeignKey('posts.id'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    position = db.Column(db.Integer, nullable=False)
    calculated_at = db.Column(db.DateTime, default=datetime.utcnow)
    ranking_type = db.Column(db.String(50), default='general')  # general, weekly, monthly
    
    # Relacionamento
    post = db.relationship('Post', backref='rankings')
    
    # Índices
    __table_args__ = (
        Index('idx_ranking_score', 'score'),
        Index('idx_ranking_position', 'position'),
        Index('idx_ranking_type_calculated', 'ranking_type', 'calculated_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'post_id': self.post_id,
            'score': self.score,
            'position': self.position,
            'calculated_at': self.calculated_at.isoformat(),
            'ranking_type': self.ranking_type,
            'post': self.post.to_dict() if self.post else None
        }

class CrawlerLog(db.Model):
    """Modelo para logs do crawler"""
    __tablename__ = 'crawler_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    level = db.Column(db.String(20), nullable=False)  # INFO, WARNING, ERROR
    message = db.Column(db.Text, nullable=False)
    module = db.Column(db.String(100))  # crawler, ranking, web_interface
    posts_processed = db.Column(db.Integer, default=0)
    execution_time = db.Column(db.Float)  # em segundos
    error_details = db.Column(db.Text)  # stack trace se houver erro
    
    # Índices
    __table_args__ = (
        Index('idx_logs_timestamp', 'timestamp'),
        Index('idx_logs_level', 'level'),
        Index('idx_logs_module', 'module'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'level': self.level,
            'message': self.message,
            'module': self.module,
            'posts_processed': self.posts_processed,
            'execution_time': self.execution_time,
            'error_details': self.error_details
        }

class CrawlerStats(db.Model):
    """Modelo para estatísticas do crawler"""
    __tablename__ = 'crawler_stats'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True)
    total_posts = db.Column(db.Integer, default=0)
    new_posts = db.Column(db.Integer, default=0)
    updated_posts = db.Column(db.Integer, default=0)
    total_tabcoins = db.Column(db.Integer, default=0)
    total_comments = db.Column(db.Integer, default=0)
    avg_score = db.Column(db.Float, default=0.0)
    execution_count = db.Column(db.Integer, default=0)
    avg_execution_time = db.Column(db.Float, default=0.0)
    
    # Índices
    __table_args__ = (
        Index('idx_stats_date', 'date'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'total_posts': self.total_posts,
            'new_posts': self.new_posts,
            'updated_posts': self.updated_posts,
            'total_tabcoins': self.total_tabcoins,
            'total_comments': self.total_comments,
            'avg_score': self.avg_score,
            'execution_count': self.execution_count,
            'avg_execution_time': self.avg_execution_time
        }