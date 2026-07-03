"""Crawler para extrair posts com tag PITCH do TabNews - Versão Prisma"""

import requests
import json
import time
import os
from datetime import datetime
from typing import List, Dict, Optional
from tqdm import tqdm
from config import Config
from prisma_adapter import prisma_adapter


class TabNewsCrawlerPrisma:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(Config.HEADERS)
        self.pitch_posts = []
        
        # Criar diretório de dados se não existir
        if not os.path.exists(Config.DATA_DIR):
            os.makedirs(Config.DATA_DIR)
    
    def log_crawler_activity(self, level: str, message: str, module: str = "crawler", 
                           posts_processed: int = 0, execution_time: float = None, 
                           error_details: str = None):
        """Registra atividade do crawler no banco"""
        try:
            log_data = {
                'level': level,
                'message': message,
                'module': module,
                'postsProcessed': posts_processed,
                'executionTime': execution_time,
                'errorDetails': error_details
            }
            prisma_adapter.create_crawler_log(log_data)
        except Exception as e:
            print(f"Erro ao registrar log: {e}")
    
    def get_posts_page(self, page: int = 1, per_page: int = 30) -> Optional[List[Dict]]:
        """Busca uma página de posts da API do TabNews"""
        try:
            url = f"{Config.TABNEWS_API_URL}?page={page}&per_page={per_page}&strategy=new"
            response = self.session.get(url)
            response.raise_for_status()
            
            return response.json()
        except requests.RequestException as e:
            error_msg = f"Erro ao buscar página {page}: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
            return None
    
    def is_pitch_post(self, post: Dict) -> bool:
        """Verifica se um post tem a tag PITCH no título"""
        title = post.get('title', '').upper()
        return Config.PITCH_TAG.upper() in title
    
    def convert_post_to_prisma_format(self, post: Dict) -> Dict:
        """Converte dados do post para o formato do Prisma"""
        # Converter strings de data para datetime
        created_at = datetime.fromisoformat(post.get('created_at').replace('Z', '+00:00')) if post.get('created_at') else datetime.now()
        updated_at = datetime.fromisoformat(post.get('updated_at').replace('Z', '+00:00')) if post.get('updated_at') else datetime.now()
        published_at = datetime.fromisoformat(post.get('published_at').replace('Z', '+00:00')) if post.get('published_at') else None
        
        return {
            'id': post.get('id'),
            'title': post.get('title'),
            'body': post.get('body', ''),
            'ownerUsername': post.get('owner_username'),
            'ownerId': post.get('owner_id'),
            'status': post.get('status', 'published'),
            'sourceUrl': f"{Config.TABNEWS_BASE_URL}/{post.get('owner_username')}/{post.get('slug')}",
            'createdAt': created_at,
            'updatedAt': updated_at,
            'publishedAt': published_at,
            'tabcoins': post.get('tabcoins', 0),
            'childrenDeepCount': post.get('children_deep_count', 0),
            'isPitch': True
        }
    
    def save_post_to_database(self, post: Dict) -> bool:
        """Salva ou atualiza um post no banco de dados"""
        try:
            post_data = self.convert_post_to_prisma_format(post)
            
            # Verificar se o post já existe
            existing_post = prisma_adapter.find_post(post_data['id'])
            
            if existing_post:
                # Atualizar post existente
                update_data = {
                    'title': post_data['title'],
                    'body': post_data['body'],
                    'tabcoins': post_data['tabcoins'],
                    'childrenDeepCount': post_data['childrenDeepCount'],
                    'updatedAt': post_data['updatedAt']
                }
                prisma_adapter.update_post(post_data['id'], update_data)
                return False  # Post atualizado, não é novo
            else:
                # Criar novo post
                prisma_adapter.create_post(post_data)
                return True  # Post novo
        except Exception as e:
            error_msg = f"Erro ao salvar post {post.get('id')}: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
            return False
    
    def crawl_pitch_posts(self, max_pages: int = None) -> Dict[str, int]:
        """Busca todos os posts com tag PITCH e salva no banco"""
        if max_pages is None:
            max_pages = Config.MAX_PAGES
        
        start_time = time.time()
        
        print(f"🚀 Iniciando busca por posts com tag {Config.PITCH_TAG}")
        print(f"📄 Buscando até {max_pages} páginas...")
        
        self.log_crawler_activity('INFO', f'Iniciando crawler - máximo {max_pages} páginas')
        
        stats = {
            'total_posts_found': 0,
            'new_posts': 0,
            'updated_posts': 0,
            'errors': 0
        }
        
        for page in tqdm(range(1, max_pages + 1), desc="Buscando páginas"):
            posts = self.get_posts_page(page, Config.POSTS_PER_PAGE)
            
            if not posts:
                stats['errors'] += 1
                break
            
            # Se não há posts na página, chegamos ao fim
            if len(posts) == 0:
                print(f"✅ Fim dos posts na página {page}")
                break
            
            # Filtrar e salvar posts com tag PITCH
            for post in posts:
                if self.is_pitch_post(post):
                    stats['total_posts_found'] += 1
                    is_new = self.save_post_to_database(post)
                    
                    if is_new:
                        stats['new_posts'] += 1
                        print(f"💡 Novo post: {post.get('title')}")
                    else:
                        stats['updated_posts'] += 1
                        print(f"🔄 Post atualizado: {post.get('title')}")
            
            # Delay entre requests para não sobrecarregar o servidor
            time.sleep(Config.REQUEST_DELAY)
        
        execution_time = time.time() - start_time
        
        # Registrar estatísticas
        self.save_crawler_stats(stats, execution_time)
        
        success_msg = f"Busca concluída! {stats['total_posts_found']} posts encontrados, {stats['new_posts']} novos, {stats['updated_posts']} atualizados"
        print(f"✅ {success_msg}")
        self.log_crawler_activity('INFO', success_msg, posts_processed=stats['total_posts_found'], execution_time=execution_time)
        
        return stats
    
    def save_crawler_stats(self, stats: Dict[str, int], execution_time: float):
        """Salva estatísticas do crawler no banco"""
        try:
            today = datetime.now().date()
            
            # Dados para atualizar
            update_data = {
                'totalPosts': stats['total_posts_found'],
                'newPosts': stats['new_posts'],
                'updatedPosts': stats['updated_posts'],
                'executionCount': 1,  # Será incrementado no upsert
                'avgExecutionTime': execution_time
            }
            
            # Dados para criar (se não existir)
            create_data = {
                'date': today,
                **update_data
            }
            
            prisma_adapter.upsert_crawler_stats(datetime.now(), update_data, create_data)
        except Exception as e:
            error_msg = f"Erro ao salvar estatísticas: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
    
    def get_post_details(self, username: str, slug: str) -> Optional[Dict]:
        """Busca detalhes completos de um post específico"""
        try:
            url = f"{Config.TABNEWS_API_URL}/{username}/{slug}"
            response = self.session.get(url)
            response.raise_for_status()
            
            return response.json()
        except requests.RequestException as e:
            error_msg = f"Erro ao buscar detalhes do post {username}/{slug}: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
            return None
    
    def get_recent_posts(self, limit: int = 10) -> List[Dict]:
        """Busca posts recentes do banco de dados"""
        try:
            return prisma_adapter.find_posts(
                order_by={'publishedAt': 'desc'},
                take=limit
            )
        except Exception as e:
            error_msg = f"Erro ao buscar posts recentes: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
            return []
    
    def get_top_posts_by_tabcoins(self, limit: int = 10) -> List[Dict]:
        """Busca posts com mais tabcoins"""
        try:
            return prisma_adapter.find_posts(
                order_by={'tabcoins': 'desc'},
                take=limit
            )
        except Exception as e:
            error_msg = f"Erro ao buscar top posts: {e}"
            print(error_msg)
            self.log_crawler_activity('ERROR', error_msg, error_details=str(e))
            return []


def main():
    """Função principal para executar o crawler"""
    crawler = TabNewsCrawlerPrisma()
    
    try:
        # Executar crawler
        stats = crawler.crawl_pitch_posts()
        
        print("\n📊 Estatísticas da execução:")
        print(f"   Posts encontrados: {stats['total_posts_found']}")
        print(f"   Posts novos: {stats['new_posts']}")
        print(f"   Posts atualizados: {stats['updated_posts']}")
        print(f"   Erros: {stats['errors']}")
        
        # Mostrar alguns posts recentes
        print("\n📰 Posts recentes:")
        recent_posts = crawler.get_recent_posts(5)
        for post in recent_posts:
            print(f"   • {post.get('title')} ({post.get('tabcoins')} tabcoins)")
        
    except Exception as e:
        error_msg = f"Erro na execução principal: {e}"
        print(f"❌ {error_msg}")
        crawler.log_crawler_activity('ERROR', error_msg, error_details=str(e))


if __name__ == "__main__":
    main()