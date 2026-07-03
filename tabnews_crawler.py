"""
Crawler para extrair posts com tag PITCH do TabNews
"""

import requests
import json
import time
import os
from datetime import datetime
from typing import List, Dict, Optional
from tqdm import tqdm
from config import Config


class TabNewsCrawler:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(Config.HEADERS)
        self.pitch_posts = []
        
        # Criar diretório de dados se não existir
        if not os.path.exists(Config.DATA_DIR):
            os.makedirs(Config.DATA_DIR)
    
    def get_posts_page(self, page: int = 1, per_page: int = 30) -> Optional[List[Dict]]:
        """
        Busca uma página de posts da API do TabNews
        """
        try:
            url = f"{Config.TABNEWS_API_URL}?page={page}&per_page={per_page}&strategy=new"
            response = self.session.get(url)
            response.raise_for_status()
            
            return response.json()
        except requests.RequestException as e:
            print(f"Erro ao buscar página {page}: {e}")
            return None
    
    def is_pitch_post(self, post: Dict) -> bool:
        """
        Verifica se um post tem a tag PITCH no título
        """
        title = post.get('title', '').upper()
        return Config.PITCH_TAG.upper() in title
    
    def extract_post_data(self, post: Dict) -> Dict:
        """
        Extrai dados relevantes de um post
        """
        return {
            'id': post.get('id'),
            'title': post.get('title'),
            'slug': post.get('slug'),
            'url': f"{Config.TABNEWS_BASE_URL}/{post.get('owner_username')}/{post.get('slug')}",
            'owner_username': post.get('owner_username'),
            'body': post.get('body', ''),
            'tabcoins': post.get('tabcoins', 0),
            'children_deep_count': post.get('children_deep_count', 0),
            'published_at': post.get('published_at'),
            'updated_at': post.get('updated_at'),
            'created_at': post.get('created_at'),
            'extracted_at': datetime.now().isoformat()
        }
    
    def crawl_pitch_posts(self, max_pages: int = None) -> List[Dict]:
        """
        Busca todos os posts com tag PITCH
        """
        if max_pages is None:
            max_pages = Config.MAX_PAGES
        
        print(f"🚀 Iniciando busca por posts com tag {Config.PITCH_TAG}")
        print(f"📄 Buscando até {max_pages} páginas...")
        
        all_posts = []
        pitch_count = 0
        
        for page in tqdm(range(1, max_pages + 1), desc="Buscando páginas"):
            posts = self.get_posts_page(page, Config.POSTS_PER_PAGE)
            
            if not posts:
                print(f"❌ Erro ao buscar página {page} ou fim dos posts")
                break
            
            # Se não há posts na página, chegamos ao fim
            if len(posts) == 0:
                print(f"✅ Fim dos posts na página {page}")
                break
            
            # Filtrar posts com tag PITCH
            for post in posts:
                if self.is_pitch_post(post):
                    pitch_data = self.extract_post_data(post)
                    all_posts.append(pitch_data)
                    pitch_count += 1
                    print(f"💡 Encontrado: {post.get('title')}")
            
            # Delay entre requests para não sobrecarregar o servidor
            time.sleep(Config.REQUEST_DELAY)
        
        print(f"✅ Busca concluída! Encontrados {pitch_count} posts com tag PITCH")
        self.pitch_posts = all_posts
        return all_posts
    
    def save_to_json(self, filename: str = None) -> str:
        """
        Salva os posts em formato JSON
        """
        if filename is None:
            filename = os.path.join(Config.DATA_DIR, Config.POSTS_FILE)
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.pitch_posts, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Posts salvos em: {filename}")
        return filename
    
    def load_from_json(self, filename: str = None) -> List[Dict]:
        """
        Carrega posts do arquivo JSON
        """
        if filename is None:
            filename = os.path.join(Config.DATA_DIR, Config.POSTS_FILE)
        
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                self.pitch_posts = json.load(f)
            print(f"📂 Posts carregados de: {filename}")
            return self.pitch_posts
        else:
            print(f"❌ Arquivo não encontrado: {filename}")
            return []
    
    def get_post_details(self, username: str, slug: str) -> Optional[Dict]:
        """
        Busca detalhes completos de um post específico
        """
        try:
            url = f"{Config.TABNEWS_API_URL}/{username}/{slug}"
            response = self.session.get(url)
            response.raise_for_status()
            
            return response.json()
        except requests.RequestException as e:
            print(f"Erro ao buscar detalhes do post {username}/{slug}: {e}")
            return None
    
    def update_posts_details(self):
        """
        Atualiza os posts com informações mais detalhadas
        """
        print("🔄 Atualizando detalhes dos posts...")
        
        for i, post in enumerate(tqdm(self.pitch_posts, desc="Atualizando posts")):
            details = self.get_post_details(post['owner_username'], post['slug'])
            
            if details:
                # Atualizar com informações mais recentes
                post.update({
                    'tabcoins': details.get('tabcoins', post['tabcoins']),
                    'children_deep_count': details.get('children_deep_count', post['children_deep_count']),
                    'body': details.get('body', post['body']),
                    'updated_at': details.get('updated_at', post['updated_at'])
                })
            
            # Delay entre requests
            time.sleep(Config.REQUEST_DELAY)
        
        print("✅ Detalhes atualizados!")


def main():
    """
    Função principal para executar o crawler
    """
    crawler = TabNewsCrawler()
    
    # Buscar posts com tag PITCH
    posts = crawler.crawl_pitch_posts()
    
    if posts:
        # Salvar em JSON
        crawler.save_to_json()
        
        # Atualizar com detalhes completos
        crawler.update_posts_details()
        
        # Salvar novamente com detalhes atualizados
        crawler.save_to_json()
        
        print(f"\n📊 Resumo:")
        print(f"   • Total de posts encontrados: {len(posts)}")
        print(f"   • Arquivo salvo em: {os.path.join(Config.DATA_DIR, Config.POSTS_FILE)}")
    else:
        print("❌ Nenhum post encontrado!")


if __name__ == "__main__":
    main()