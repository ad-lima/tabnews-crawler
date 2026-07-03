"""
Script principal do My Crawler - TabNews
"""

import argparse
import sys
import os
from datetime import datetime
from flask import Flask

# Importar módulos do projeto
from tabnews_crawler import TabNewsCrawler
from data_manager import DataManager
from ranking_analyzer import RankingAnalyzer
from config import get_config
from database import DatabaseManager
from loguru import logger


def run_crawler(max_pages=None):
    """
    Executa o crawler para buscar posts PITCH
    """
    logger.info("🚀 Iniciando My Crawler - TabNews...")
    
    # Executar diretamente
    crawler = TabNewsCrawler()
    
    # Buscar posts
    posts = crawler.crawl_pitch_posts(max_pages)
    
    if posts:
        # Salvar dados
        crawler.save_to_json()
        
        # Atualizar detalhes
        crawler.update_posts_details()
        
        # Salvar novamente com detalhes atualizados
        crawler.save_to_json()
        
        logger.info(f"✅ Crawler concluído! {len(posts)} posts encontrados.")
        return True
    else:
        logger.warning("❌ Nenhum post encontrado.")
        return False


def run_analysis():
    """
    Executa análise e gera ranking
    """
    logger.info("📊 Iniciando análise dos dados...")
    
    # Executar diretamente
    analyzer = RankingAnalyzer()
    
    # Carregar dados
    posts = analyzer.load_data()
    
    if not posts:
        logger.warning("❌ Nenhum dado encontrado. Execute o crawler primeiro.")
        return False
    
    # Gerar relatório completo
    report_file = analyzer.generate_report()
    
    logger.info(f"✅ Análise concluída!")
    logger.info(f"📋 Relatório salvo em: {report_file}")
    
    return True


def export_data():
    """
    Exporta dados em diferentes formatos
    """
    print("💾 Exportando dados...")
    
    dm = DataManager()
    
    # Carregar dados
    data = dm.load_from_json()
    
    if not data:
        print("❌ Nenhum dado encontrado. Execute o crawler primeiro.")
        return False
    
    # Exportar CSV
    csv_file = dm.save_to_csv(data)
    print(f"📄 CSV exportado: {csv_file}")
    
    # Gerar resumo
    summary_file = dm.export_summary(data)
    print(f"📋 Resumo exportado: {summary_file}")
    
    # Criar backup
    backup_file = dm.backup_data(data)
    print(f"💾 Backup criado: {backup_file}")
    
    # Mostrar estatísticas
    stats = dm.get_data_stats(data)
    print(f"\n📊 Estatísticas:")
    print(f"   • Total de posts: {stats.get('total_posts', 0)}")
    print(f"   • Total de tabcoins: {stats.get('total_tabcoins', 0)}")
    print(f"   • Total de comentários: {stats.get('total_comments', 0)}")
    print(f"   • Autores únicos: {stats.get('unique_authors', 0)}")
    
    return True


def init_system(app=None):
    """
    Inicializa o banco de dados
    """
    logger.info("🔧 Inicializando sistema...")
    
    try:
        # Carregar configuração
        config = get_config()
        
        # Inicializar banco de dados apenas se app for fornecido
        if app:
            app.config.from_object(config)
            
            db_manager = DatabaseManager()
            db_manager.init_app(app)
            
            with app.app_context():
                db_manager.create_tables()
        
        logger.info("✅ Sistema inicializado com sucesso")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar sistema: {e}")
        return False

def run_health_check():
    """
    Executa verificação básica do sistema
    """
    logger.info("🏥 Executando verificação do sistema...")
    
    try:
        # Verificar se o banco de dados está acessível
        db_manager = DatabaseManager()
        db_status = "✅ Conectado" if db_manager else "❌ Erro"
        
        print("📊 Status do Sistema:")
        print(f"   {db_status} Banco de dados")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro na verificação: {e}")
        return False

def run_web_interface():
    """
    Inicia a interface web
    """
    logger.info("🌐 Iniciando interface web...")
    
    try:
        from web_interface import app
        from dev_config import configure_dev_app, get_dev_run_config, setup_live_reload_monitoring
        
        # Configurar app para desenvolvimento
        app = configure_dev_app(app)
        
        # Configurar monitoramento de arquivos
        extra_files = setup_live_reload_monitoring()
        
        logger.info("📱 Interface disponível em: http://localhost:5000")
        logger.info("🔄 Live reload ativado - arquivos serão recarregados automaticamente")
        logger.info("👀 Monitorando templates, Python files e static files")
        
        # Usar configurações de desenvolvimento
        run_config = get_dev_run_config()
        run_config['extra_files'] = extra_files
        
        app.run(**run_config)
        
    except ImportError:
        logger.error("❌ Erro ao importar Flask. Instale as dependências: pip install -r requirements.txt")
        return False
    except Exception as e:
        logger.error(f"❌ Erro ao iniciar interface web: {e}")
        return False


def show_status():
    """
    Mostra status dos dados existentes e sistemas
    """
    logger.info("📊 Verificando status do sistema...")
    
    # Status dos dados JSON (compatibilidade)
    dm = DataManager()
    data = dm.load_from_json()
    
    print("📊 Status dos dados (JSON):")
    if data:
        stats = dm.get_data_stats(data)
        print(f"✅ Dados encontrados:")
        print(f"   • Total de posts: {stats.get('total_posts', 0)}")
        print(f"   • Período: {stats.get('date_range', {}).get('oldest', 'N/A')} até {stats.get('date_range', {}).get('newest', 'N/A')}")
        print(f"   • Última atualização: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        # Verificar se existem arquivos de análise
        ranking_file = os.path.join('data', 'ranking.json')
        if os.path.exists(ranking_file):
            print(f"✅ Ranking disponível: {ranking_file}")
        else:
            print("⚠️  Ranking não encontrado. Execute: python main.py --analyze")
        
        # Verificar arquivos de exportação
        csv_file = os.path.join('data', 'pitch_posts.csv')
        if os.path.exists(csv_file):
            print(f"✅ CSV disponível: {csv_file}")
        
        summary_file = os.path.join('data', 'summary.txt')
        if os.path.exists(summary_file):
            print(f"✅ Resumo disponível: {summary_file}")
    else:
        print("❌ Nenhum dado JSON encontrado.")
    
    print("\n🏥 Status do sistema:")
    
    # Health check básico
    try:
        # Verificar banco de dados
        config = get_config()
        app = Flask(__name__)
        app.config.from_object(config)
        
        db_manager = DatabaseManager()
        db_manager.init_app(app)
        
        with app.app_context():
            db_health = db_manager.health_check()
            if db_health['database'] == 'healthy':
                print("✅ PostgreSQL: Conectado")
            else:
                print(f"❌ PostgreSQL: {db_health['database']}")
            
            if db_health['redis'] == 'healthy':
                print("✅ Redis: Conectado")
            else:
                print(f"❌ Redis: {db_health['redis']}")
        
    except Exception as e:
        logger.error(f"❌ Erro ao verificar status do sistema: {e}")
        print(f"❌ Erro ao verificar sistema: {e}")
    
    print("\n💡 Comandos disponíveis:")
    print("   • python main.py --init     : Inicializar sistemas")
    print("   • python main.py --health   : Health check completo")
    print("   • python main.py --crawl    : Executar crawler")
    print("   • python main.py --analyze  : Executar análise")
    print("   • python main.py --web      : Iniciar interface web")


def main():
    """
    Função principal com argumentos de linha de comando
    """
    parser = argparse.ArgumentParser(description='My Crawler - TabNews SaaS - Sistema completo de análise')
    
    # Argumentos principais
    parser.add_argument('--init', action='store_true',
                       help='Inicializa o banco de dados')
    parser.add_argument('--crawl', action='store_true', 
                       help='Executa o crawler para buscar posts PITCH')
    parser.add_argument('--analyze', action='store_true',
                       help='Executa análise e gera ranking dos posts')
    parser.add_argument('--export', action='store_true',
                       help='Exporta dados em diferentes formatos')
    parser.add_argument('--web', action='store_true',
                       help='Inicia interface web')
    parser.add_argument('--status', action='store_true',
                       help='Mostra status dos dados e sistemas')
    parser.add_argument('--health', action='store_true',
                       help='Executa health check completo do sistema')
    
    # Argumentos de configuração
    parser.add_argument('--pages', type=int, default=50,
                       help='Número máximo de páginas para buscar (padrão: 50)')
    parser.add_argument('--env', type=str, default='development',
                       choices=['development', 'production', 'testing'],
                       help='Ambiente de execução (padrão: development)')
    
    args = parser.parse_args()
    
    # Se nenhum argumento foi fornecido, mostrar ajuda
    if not any(vars(args).values()):
        parser.print_help()
        return
    
    # Configurar ambiente
    os.environ['FLASK_ENV'] = args.env
    
    print("=" * 70)
    print("🚀 My Crawler - TabNews SAAS - SISTEMA COMPLETO")
    print(f"🌍 Ambiente: {args.env.upper()}")
    print("=" * 70)
    
    success = True
    
    # Inicialização do sistema
    if args.init:
        logger.info("🔧 Inicializando sistemas...")
        success &= init_system()
    
    # Status do sistema
    if args.status:
        show_status()
    
    # Health check
    if args.health:
        success &= run_health_check()
    
    # Operações principais
    if args.crawl:
        success &= run_crawler(args.pages)
    
    if args.analyze:
        success &= run_analysis()
    
    if args.export:
        success &= export_data()
    
    # Interface web
    if args.web:
        run_web_interface()
    
    # Mensagem final
    if success and (args.crawl or args.analyze or args.export or args.init):
        logger.info("\n🎉 Todas as operações concluídas com sucesso!")
        print("\n💡 Próximos passos:")
        print("   • python main.py --web      : Iniciar interface web")
        print("   • python main.py --status   : Verificar status")
        print("   • python main.py --health   : Health check")
    
    print("=" * 70)


if __name__ == "__main__":
    main()