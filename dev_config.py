# Configuração específica para desenvolvimento com live reload

import os
from flask import Flask
from pathlib import Path


def configure_dev_app(app: Flask):
    """Configura a aplicação Flask para desenvolvimento com live reload"""
    # Configurações de desenvolvimento
    app.config['DEBUG'] = True
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
    
    # Desabilitar cache para desenvolvimento
    app.config['CACHE_TYPE'] = 'null'
    
    # Configurações de live reload
    app.jinja_env.auto_reload = True
    app.config['EXPLAIN_TEMPLATE_LOADING'] = True
    
    return app


def get_dev_run_config():
    """Retorna configurações para execução em modo desenvolvimento"""
    return {
        'debug': True,
        'use_reloader': True,
        'use_debugger': True,
        'host': '0.0.0.0',
        'port': 5000,
        'threaded': True
    }


def setup_live_reload_monitoring():
    """Configura monitoramento adicional de arquivos para live reload"""
    # Adicionar diretórios para monitoramento
    project_root = Path(__file__).parent
    
    # Arquivos Python
    python_files = list(project_root.glob('*.py'))
    
    # Templates
    template_files = list((project_root / 'templates').glob('**/*.html'))
    
    # CSS/JS se existirem
    static_files = []
    static_dir = project_root / 'static'
    if static_dir.exists():
        static_files = list(static_dir.glob('**/*'))
    
    monitored_files = python_files + template_files + static_files
    
    print(f"🔍 Monitorando {len(monitored_files)} arquivos para live reload")
    
    return [str(f) for f in monitored_files]