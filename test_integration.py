"""Script de teste para verificar a integração do crawler com o banco de dados"""

import os
import sys
from datetime import datetime

# Adicionar o diretório atual ao path para importar os módulos
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from prisma_adapter import prisma_adapter
from config import Config

def test_database_connection():
    """Testa a conexão com o banco de dados"""
    print("🔍 Testando conexão com o banco de dados...")
    
    try:
        # Testar criação de um log
        test_log = {
            'level': 'INFO',
            'message': 'Teste de integração do crawler',
            'module': 'test',
            'postsProcessed': 0,
            'executionTime': 1.5,
            'errorDetails': None
        }
        
        result = prisma_adapter.create_crawler_log(test_log)
        print(f"✅ Log de teste criado com sucesso: {result}")
        
        # Testar criação de estatísticas
        test_stats = {
            'date': datetime.now().date(),
            'totalPosts': 10,
            'newPosts': 5,
            'updatedPosts': 3,
            'executionCount': 1,
            'avgExecutionTime': 2.5
        }
        
        stats_result = prisma_adapter.upsert_crawler_stats(
            datetime.now(),
            test_stats,
            test_stats
        )
        print(f"✅ Estatísticas de teste criadas com sucesso: {stats_result}")
        
        print("\n🎉 Integração com o banco de dados funcionando corretamente!")
        return True
        
    except Exception as e:
        print(f"❌ Erro na integração: {e}")
        return False

def test_post_operations():
    """Testa operações com posts"""
    print("\n🔍 Testando operações com posts...")
    
    try:
        # Criar um post de teste
        test_post = {
            'id': 'test-post-123',
            'title': '[PITCH] Teste de Integração',
            'body': 'Este é um post de teste para verificar a integração.',
            'ownerUsername': 'test-user',
            'ownerId': 'test-user-id',
            'status': 'published',
            'sourceUrl': 'https://tabnews.com.br/test-user/test-post',
            'createdAt': datetime.now(),
            'updatedAt': datetime.now(),
            'publishedAt': datetime.now(),
            'tabcoins': 5,
            'childrenDeepCount': 0,
            'isPitch': True
        }
        
        # Criar post
        created_post = prisma_adapter.create_post(test_post)
        print(f"✅ Post de teste criado: {created_post.get('title')}")
        
        # Buscar post
        found_post = prisma_adapter.find_post('test-post-123')
        if found_post:
            print(f"✅ Post encontrado: {found_post.get('title')}")
        
        # Atualizar post
        update_data = {
            'tabcoins': 10,
            'updatedAt': datetime.now()
        }
        updated_post = prisma_adapter.update_post('test-post-123', update_data)
        print(f"✅ Post atualizado: tabcoins = {updated_post.get('tabcoins')}")
        
        # Buscar posts recentes
        recent_posts = prisma_adapter.find_posts(
            order_by={'publishedAt': 'desc'},
            take=5
        )
        print(f"✅ Encontrados {len(recent_posts)} posts recentes")
        
        print("\n🎉 Operações com posts funcionando corretamente!")
        return True
        
    except Exception as e:
        print(f"❌ Erro nas operações com posts: {e}")
        return False

def test_config():
    """Testa a configuração do crawler"""
    print("\n🔍 Testando configuração...")
    
    try:
        print(f"📡 API URL: {Config.TABNEWS_API_URL}")
        print(f"🏷️  Tag PITCH: {Config.PITCH_TAG}")
        print(f"📄 Páginas máximas: {Config.MAX_PAGES}")
        print(f"📊 Posts por página: {Config.POSTS_PER_PAGE}")
        print(f"⏱️  Delay entre requests: {Config.REQUEST_DELAY}s")
        
        # Verificar se DATABASE_URL está configurada
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            print(f"✅ DATABASE_URL configurada: {database_url[:50]}...")
        else:
            print("❌ DATABASE_URL não encontrada")
            return False
        
        print("\n✅ Configuração válida!")
        return True
        
    except Exception as e:
        print(f"❌ Erro na configuração: {e}")
        return False

def main():
    """Executa todos os testes de integração"""
    print("🚀 Iniciando testes de integração do TabNews Crawler")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 3
    
    # Teste 1: Configuração
    if test_config():
        tests_passed += 1
    
    # Teste 2: Conexão com banco
    if test_database_connection():
        tests_passed += 1
    
    # Teste 3: Operações com posts
    if test_post_operations():
        tests_passed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 Resultados: {tests_passed}/{total_tests} testes passaram")
    
    if tests_passed == total_tests:
        print("🎉 Todos os testes passaram! A integração está funcionando.")
        print("\n🚀 O crawler está pronto para uso!")
        print("\n📝 Para executar o crawler:")
        print("   python tabnews_crawler_prisma.py")
    else:
        print("❌ Alguns testes falharam. Verifique a configuração.")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)