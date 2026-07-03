"""
Gerenciador de dados para o crawler TabNews
"""

import json
import csv
import pandas as pd
import os
from datetime import datetime
from typing import List, Dict, Optional
from config import get_config
from database import db_manager
from models import Post, Ranking, CrawlerStats
from loguru import logger
from flask import current_app


class DataManager:
    def __init__(self, app=None):
        self.config = get_config()
        self.app = app
        
        # Criar diretório de dados se não existir (para compatibilidade)
        if not os.path.exists(self.config.DATA_DIR):
            os.makedirs(self.config.DATA_DIR)
        
        # Inicializar banco de dados se app for fornecido
        if app:
            db_manager.init_app(app)
    
    def init_app(self, app):
        """Inicializa com aplicação Flask"""
        self.app = app
        db_manager.init_app(app)
    
    def save_posts_to_db(self, posts_data: List[Dict]) -> int:
        """
        Salva posts no banco de dados PostgreSQL
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        saved_count = 0
        errors = []
        
        with self.app.app_context():
            for post_data in posts_data:
                try:
                    post, action = db_manager.save_post(post_data)
                    saved_count += 1
                    logger.debug(f"Post {action}: {post.id}")
                except Exception as e:
                    error_msg = f"Erro ao salvar post {post_data.get('id', 'unknown')}: {e}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            if errors:
                logger.warning(f"Erros durante salvamento: {len(errors)} de {len(posts_data)}")
            
            logger.info(f"Posts salvos no banco: {saved_count}/{len(posts_data)}")
            return saved_count
    
    def get_posts_from_db(self, limit: Optional[int] = None, offset: int = 0, 
                         order_by: str = 'published_at') -> List[Dict]:
        """
        Recupera posts do banco de dados
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        with self.app.app_context():
            return db_manager.get_posts(limit=limit, offset=offset, order_by=order_by)
    
    def save_ranking_to_db(self, ranking_data: List[Dict], ranking_type: str = 'general') -> bool:
        """
        Salva ranking no banco de dados
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        try:
            with self.app.app_context():
                db_manager.save_ranking(ranking_data, ranking_type)
                logger.info(f"Ranking {ranking_type} salvo com {len(ranking_data)} itens")
                return True
        except Exception as e:
            logger.error(f"Erro ao salvar ranking: {e}")
            return False
    
    def get_ranking_from_db(self, ranking_type: str = 'general', limit: int = 50) -> List[Dict]:
        """
        Recupera ranking do banco de dados
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        with self.app.app_context():
            return db_manager.get_ranking(ranking_type=ranking_type, limit=limit)
    
    def get_stats_from_db(self) -> Dict:
        """
        Recupera estatísticas do banco de dados
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        with self.app.app_context():
            return db_manager.get_stats()
    
    def update_daily_stats(self, stats_data: Dict) -> bool:
        """
        Atualiza estatísticas diárias
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        try:
            with self.app.app_context():
                db_manager.update_daily_stats(stats_data)
                return True
        except Exception as e:
            logger.error(f"Erro ao atualizar estatísticas: {e}")
            return False
    
    def save_to_json(self, data: List[Dict], filename: str = None) -> str:
        """
        Salva dados em formato JSON (mantido para compatibilidade)
        """
        if filename is None:
            filename = os.path.join(self.config.DATA_DIR, self.config.POSTS_FILE)
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return filename
    
    def load_from_json(self, filename: str = None) -> List[Dict]:
        """
        Carrega dados do arquivo JSON (mantido para compatibilidade)
        """
        if filename is None:
            filename = os.path.join(self.config.DATA_DIR, self.config.POSTS_FILE)
        
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_to_csv(self, data: List[Dict], filename: str = None) -> str:
        """
        Salva dados em formato CSV
        """
        if filename is None:
            filename = os.path.join(self.config.DATA_DIR, self.config.CSV_FILE)
        
        if not data:
            return filename
        
        # Usar pandas para melhor formatação do CSV
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False, encoding='utf-8')
        
        return filename
    
    def load_from_csv(self, filename: str = None) -> List[Dict]:
        """
        Carrega dados do arquivo CSV
        """
        if filename is None:
            filename = os.path.join(self.config.DATA_DIR, self.config.CSV_FILE)
        
        if os.path.exists(filename):
            df = pd.read_csv(filename, encoding='utf-8')
            return df.to_dict('records')
        return []
    
    def export_summary(self, data: List[Dict]) -> str:
        """
        Exporta um resumo dos dados coletados
        """
        summary_file = os.path.join(self.config.DATA_DIR, 'summary.txt')
        
        total_posts = len(data)
        total_tabcoins = sum(post.get('tabcoins', 0) for post in data)
        total_comments = sum(post.get('children_deep_count', 0) for post in data)
        
        # Posts mais populares (por tabcoins)
        top_by_tabcoins = sorted(data, key=lambda x: x.get('tabcoins', 0), reverse=True)[:5]
        
        # Posts com mais comentários
        top_by_comments = sorted(data, key=lambda x: x.get('children_deep_count', 0), reverse=True)[:5]
        
        # Posts mais recentes
        recent_posts = sorted(data, key=lambda x: x.get('published_at', ''), reverse=True)[:5]
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("RESUMO DOS POSTS COM TAG PITCH - TABNEWS\n")
            f.write("=" * 60 + "\n")
            f.write(f"Data da extração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            
            f.write("📊 ESTATÍSTICAS GERAIS\n")
            f.write("-" * 30 + "\n")
            f.write(f"Total de posts encontrados: {total_posts}\n")
            f.write(f"Total de tabcoins: {total_tabcoins}\n")
            f.write(f"Total de comentários: {total_comments}\n")
            f.write(f"Média de tabcoins por post: {total_tabcoins/total_posts if total_posts > 0 else 0:.2f}\n")
            f.write(f"Média de comentários por post: {total_comments/total_posts if total_posts > 0 else 0:.2f}\n\n")
            
            f.write("🏆 TOP 5 - MAIS TABCOINS\n")
            f.write("-" * 30 + "\n")
            for i, post in enumerate(top_by_tabcoins, 1):
                f.write(f"{i}. {post.get('title', 'Sem título')} ({post.get('tabcoins', 0)} tabcoins)\n")
                f.write(f"   URL: {post.get('url', '')}\n\n")
            
            f.write("💬 TOP 5 - MAIS COMENTÁRIOS\n")
            f.write("-" * 30 + "\n")
            for i, post in enumerate(top_by_comments, 1):
                f.write(f"{i}. {post.get('title', 'Sem título')} ({post.get('children_deep_count', 0)} comentários)\n")
                f.write(f"   URL: {post.get('url', '')}\n\n")
            
            f.write("🆕 TOP 5 - MAIS RECENTES\n")
            f.write("-" * 30 + "\n")
            for i, post in enumerate(recent_posts, 1):
                published = post.get('published_at', '')
                if published:
                    try:
                        date_obj = datetime.fromisoformat(published.replace('Z', '+00:00'))
                        formatted_date = date_obj.strftime('%d/%m/%Y %H:%M')
                    except:
                        formatted_date = published
                else:
                    formatted_date = 'Data não disponível'
                
                f.write(f"{i}. {post.get('title', 'Sem título')} ({formatted_date})\n")
                f.write(f"   URL: {post.get('url', '')}\n\n")
        
        return summary_file
    
    def get_data_stats(self, data: List[Dict]) -> Dict:
        """
        Retorna estatísticas dos dados
        """
        if not data:
            return {}
        
        return {
            'total_posts': len(data),
            'total_tabcoins': sum(post.get('tabcoins', 0) for post in data),
            'total_comments': sum(post.get('children_deep_count', 0) for post in data),
            'avg_tabcoins': sum(post.get('tabcoins', 0) for post in data) / len(data),
            'avg_comments': sum(post.get('children_deep_count', 0) for post in data) / len(data),
            'unique_authors': len(set(post.get('owner_username', '') for post in data)),
            'date_range': {
                'oldest': min(post.get('published_at', '') for post in data if post.get('published_at')),
                'newest': max(post.get('published_at', '') for post in data if post.get('published_at'))
            }
        }
    
    def backup_data(self, data: List[Dict]) -> str:
        """
        Cria backup dos dados com timestamp
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(self.config.DATA_DIR, f'backup_pitch_posts_{timestamp}.json')
        
        return self.save_to_json(data, backup_file)
    
    def migrate_json_to_db(self) -> bool:
        """
        Migra dados existentes do JSON para o banco de dados
        """
        if not self.app:
            raise RuntimeError("Flask app não inicializado. Use init_app() primeiro.")
        
        try:
            # Carregar dados do JSON
            json_data = self.load_from_json()
            if not json_data:
                logger.info("Nenhum dado JSON encontrado para migrar")
                return True
            
            # Salvar no banco
            saved_count = self.save_posts_to_db(json_data)
            
            # Criar backup do JSON antes de migrar
            backup_file = self.backup_data(json_data)
            logger.info(f"Backup JSON criado: {backup_file}")
            
            logger.info(f"Migração concluída: {saved_count} posts migrados do JSON para PostgreSQL")
            return True
            
        except Exception as e:
            logger.error(f"Erro durante migração: {e}")
            return False
    
    def health_check(self) -> Dict:
        """
        Verifica saúde do sistema de dados
        """
        health = {
            'json_files': {},
            'database': {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Verificar arquivos JSON
        try:
            json_file = os.path.join(self.config.DATA_DIR, self.config.POSTS_FILE)
            if os.path.exists(json_file):
                data = self.load_from_json()
                health['json_files'] = {
                    'status': 'healthy',
                    'posts_count': len(data),
                    'file_size': os.path.getsize(json_file)
                }
            else:
                health['json_files'] = {'status': 'no_file'}
        except Exception as e:
            health['json_files'] = {'status': 'error', 'error': str(e)}
        
        # Verificar banco de dados
        if self.app:
            try:
                with self.app.app_context():
                    health['database'] = db_manager.health_check()
            except Exception as e:
                health['database'] = {'status': 'error', 'error': str(e)}
        else:
            health['database'] = {'status': 'not_initialized'}
        
        return health


def main():
    """
    Teste do gerenciador de dados
    """
    dm = DataManager()
    
    # Carregar dados existentes
    data = dm.load_from_json()
    
    if data:
        print(f"📂 Dados carregados: {len(data)} posts")
        
        # Salvar em CSV
        csv_file = dm.save_to_csv(data)
        print(f"💾 CSV salvo em: {csv_file}")
        
        # Gerar resumo
        summary_file = dm.export_summary(data)
        print(f"📋 Resumo salvo em: {summary_file}")
        
        # Mostrar estatísticas
        stats = dm.get_data_stats(data)
        print(f"📊 Estatísticas: {stats}")
        
        # Criar backup
        backup_file = dm.backup_data(data)
        print(f"💾 Backup criado: {backup_file}")
    else:
        print("❌ Nenhum dado encontrado. Execute o crawler primeiro.")


if __name__ == "__main__":
    main()