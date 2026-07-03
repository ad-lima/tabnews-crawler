"""
Interface web para visualizar os resultados do crawler TabNews
"""

from flask import Flask, render_template, jsonify, request
import json
import os
from datetime import datetime
import config
import re
from data_manager import DataManager
from ranking_analyzer import RankingAnalyzer
# Imports da newsletter (com tratamento de erro)
try:
    from newsletter_routes import newsletter_bp
    from newsletter_scheduler import NewsletterScheduler
    from email_service import EmailService
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    NEWSLETTER_AVAILABLE = True
    print("✅ Newsletter disponível")
except ImportError as e:
    print(f"⚠️ Newsletter não disponível: {e}")
    NEWSLETTER_AVAILABLE = False
    newsletter_bp = None

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tabnews-crawler-secret-key'

# Configurações da newsletter (se disponível)
if NEWSLETTER_AVAILABLE:
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///newsletter.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Configurações de email
    app.config['SMTP_SERVER'] = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    app.config['SMTP_PORT'] = int(os.getenv('SMTP_PORT', '587'))
    app.config['SMTP_USERNAME'] = os.getenv('SMTP_USERNAME', '')
    app.config['SMTP_PASSWORD'] = os.getenv('SMTP_PASSWORD', '')
    app.config['SENDGRID_API_KEY'] = os.getenv('SENDGRID_API_KEY', '')
    app.config['AWS_ACCESS_KEY_ID'] = os.getenv('AWS_ACCESS_KEY_ID', '')
    app.config['AWS_SECRET_ACCESS_KEY'] = os.getenv('AWS_SECRET_ACCESS_KEY', '')
    app.config['AWS_REGION'] = os.getenv('AWS_REGION', 'us-east-1')
    app.config['ADMIN_EMAILS'] = os.getenv('ADMIN_EMAILS', '').split(',') if os.getenv('ADMIN_EMAILS') else []
    
    # As instâncias serão criadas na rota de inicialização
    
    # Rate limiting
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"]
    )
    
    # Registrar blueprint da newsletter
    app.register_blueprint(newsletter_bp)

# Instâncias dos módulos
data_manager = DataManager()
analyzer = RankingAnalyzer()


@app.route('/')
def index():
    """
    Página principal
    """
    return render_template('index.html')


@app.route('/api/posts')
def get_posts():
    """
    API para obter posts com suporte a busca, ordenação e paginação
    """
    try:
        posts = data_manager.load_from_json()
        
        # Parâmetros de filtro
        q = request.args.get('q', '').strip().lower()
        limit = request.args.get('limit', 12, type=int)
        page = request.args.get('page', 1, type=int)
        sort_by = request.args.get('sort', 'tabcoins')  # tabcoins, comments, date
        
        # 1. Filtrar por busca (se houver)
        if q:
            ai_synonyms = {'ia', 'ai', 'inteligência artificial', 'inteligencia artificial', 'artificial intelligence'}
            if q in ai_synonyms:
                pattern = re.compile(r'\b(ia|ai|inteligênc?ia\s+artificial|artificial\s+intelligence)\b', re.IGNORECASE)
                posts = [
                    p for p in posts
                    if pattern.search(p.get('title', '')) or pattern.search(p.get('body', ''))
                ]
            else:
                posts = [
                    p for p in posts
                    if q in p.get('title', '').lower() or q in p.get('body', '').lower()
                ]
        
        # 2. Ordenar posts
        if sort_by == 'tabcoins':
            posts.sort(key=lambda x: x.get('tabcoins', 0), reverse=True)
        elif sort_by == 'comments':
            posts.sort(key=lambda x: x.get('children_deep_count', 0), reverse=True)
        elif sort_by == 'date':
            posts.sort(key=lambda x: x.get('published_at', ''), reverse=True)
        
        total_filtered = len(posts)
        
        # 3. Paginação
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        paginated_posts = posts[start_idx:end_idx]
        
        return jsonify({
            'success': True,
            'total': total_filtered,
            'posts': paginated_posts,
            'page': page,
            'limit': limit,
            'has_more': end_idx < total_filtered
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/ranking')
def get_ranking():
    """
    API para obter ranking
    """
    try:
        analyzer.load_data()
        ranked_posts = analyzer.generate_ranking()
        
        limit = request.args.get('limit', 20, type=int)
        
        return jsonify({
            'success': True,
            'total': len(ranked_posts),
            'ranking': ranked_posts[:limit]
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/trends')
def get_trends():
    """
    API para obter tendências
    """
    try:
        analyzer.load_data()
        trends = analyzer.analyze_trends()
        
        return jsonify({
            'success': True,
            'trends': trends
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/suggestions')
def get_suggestions():
    """
    API para obter sugestões de ideias
    """
    try:
        analyzer.load_data()
        trends = analyzer.analyze_trends()
        suggestions = analyzer.suggest_ideas(trends)
        
        return jsonify({
            'success': True,
            'suggestions': suggestions
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats')
def get_stats():
    """
    API para obter estatísticas gerais
    """
    try:
        posts = data_manager.load_from_json()
        stats = data_manager.get_data_stats(posts)
        
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/ranking')
def ranking_page():
    """
    Página de ranking
    """
    return render_template('ranking.html')


@app.route('/trends')
def trends_page():
    """
    Página de tendências
    """
    return render_template('trends.html')


@app.route('/suggestions')
def suggestions_page():
    """
    Página de sugestões
    """
    return render_template('suggestions.html')


@app.route('/init-newsletter')
def init_newsletter_route():
    """
    Rota para inicializar o sistema de newsletter
    """
    if not NEWSLETTER_AVAILABLE:
        return jsonify({'error': 'Newsletter não disponível - dependências não instaladas'}), 500
        
    try:
        # Importar classes e db dentro do contexto
        from models import db
        from email_service import EmailService
        from newsletter_scheduler import NewsletterScheduler
        
        # Inicializar db com a aplicação
        db.init_app(app)
        
        # Criar e inicializar serviços
        email_service = EmailService()
        newsletter_scheduler = NewsletterScheduler()
        
        email_service.init_app(app)
        newsletter_scheduler.init_app(app)
        
        # Criar tabelas do banco de dados
        with app.app_context():
            db.create_all()
        
        # Iniciar agendador
        newsletter_scheduler.start()
        
        return jsonify({
            'message': 'Sistema de newsletter inicializado com sucesso',
            'database': 'Configurado',
            'scheduler': 'Ativo'
        })
        
    except Exception as e:
        return jsonify({'error': f'Erro ao inicializar newsletter: {str(e)}'}), 500


def init_newsletter_system():
    """
    Inicializa o sistema de newsletter
    """
    if not NEWSLETTER_AVAILABLE:
        print("📧 Newsletter não disponível - dependências não instaladas")
        return
        
    try:
        with app.app_context():
            # Criar tabelas do banco de dados
            db.create_all()
            
            print("📧 Sistema de newsletter inicializado")
            print("📊 Banco de dados da newsletter configurado")
            
        # Iniciar agendador fora do contexto da aplicação
        newsletter_scheduler.start()
        print("📅 Agendador de newsletter ativo")
        
    except Exception as e:
        print(f"⚠️ Erro ao inicializar newsletter: {e}")
        print("📧 Newsletter funcionará sem agendador automático")


if __name__ == '__main__':
    # Criar diretório de templates se não existir
    templates_dir = 'templates'
    if not os.path.exists(templates_dir):
        os.makedirs(templates_dir)
    
    try:
        # Importar configurações de desenvolvimento
        from dev_config import configure_dev_app, get_dev_run_config, setup_live_reload_monitoring
        
        # Configurar app para desenvolvimento
        app = configure_dev_app(app)
        
        # Configurar monitoramento de arquivos
        extra_files = setup_live_reload_monitoring()

        print("🚀 Iniciando interface web...")
        print("📱 Acesse: http://localhost:5000")
        if NEWSLETTER_AVAILABLE:
            print("📧 Newsletter: http://localhost:5000/newsletter")
            print("🔧 Inicialize a newsletter em: http://localhost:5000/init-newsletter")
        print("🔄 Live reload ativado - arquivos serão recarregados automaticamente")
        print("👀 Monitorando templates, Python files e static files")
        
        # Usar configurações de desenvolvimento
        run_config = get_dev_run_config()
        run_config['extra_files'] = extra_files

        app.run(**run_config)
        
    except ImportError:
        print("⚠️ Configurações de desenvolvimento não encontradas, usando configuração básica")
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=True)