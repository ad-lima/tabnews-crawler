"""Sistema de agendamento automático para o TabNews Crawler"""

import schedule
import time
import threading
import os
import sys
from datetime import datetime, timedelta
from typing import Optional
import json
from pathlib import Path

# Adicionar o diretório atual ao path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tabnews_crawler_prisma import TabNewsCrawlerPrisma
from prisma_adapter import prisma_adapter
from config import Config

class CrawlerScheduler:
    def __init__(self):
        self.crawler = TabNewsCrawlerPrisma()
        self.is_running = False
        self.last_execution = None
        self.scheduler_thread = None
        self.config_file = Path(__file__).parent / "scheduler_config.json"
        self.load_config()
    
    def load_config(self):
        """Carrega configurações do agendador"""
        default_config = {
            "enabled": True,
            "interval_hours": 6,
            "max_pages": 10,
            "run_on_startup": False,
            "quiet_mode": False,
            "schedule_times": ["06:00", "12:00", "18:00"],  # Horários específicos
            "use_interval": True,  # True para intervalo, False para horários específicos
            "max_execution_time": 300  # 5 minutos máximo
        }
        
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # Mesclar com configurações padrão
                    self.config = {**default_config, **loaded_config}
            else:
                self.config = default_config
                self.save_config()
        except Exception as e:
            print(f"Erro ao carregar configuração: {e}")
            self.config = default_config
    
    def save_config(self):
        """Salva configurações do agendador"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar configuração: {e}")
    
    def log_scheduler_activity(self, message: str, level: str = "INFO"):
        """Registra atividade do agendador"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] [{level}] Scheduler: {message}"
        
        if not self.config.get("quiet_mode", False):
            print(log_message)
        
        # Registrar no banco de dados
        try:
            self.crawler.log_crawler_activity(
                level=level,
                message=message,
                module="scheduler"
            )
        except Exception as e:
            print(f"Erro ao registrar log no banco: {e}")
    
    def run_crawler_job(self):
        """Executa o crawler como um job agendado"""
        if self.is_running:
            self.log_scheduler_activity("Crawler já está em execução, pulando...", "WARNING")
            return
        
        self.is_running = True
        start_time = datetime.now()
        
        try:
            self.log_scheduler_activity("Iniciando execução agendada do crawler")
            
            # Executar crawler com timeout
            max_pages = self.config.get("max_pages", 10)
            stats = self.crawler.crawl_pitch_posts(max_pages=max_pages)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Log de sucesso
            success_msg = f"Execução concluída em {execution_time:.1f}s - {stats['total_posts_found']} posts, {stats['new_posts']} novos"
            self.log_scheduler_activity(success_msg)
            
            self.last_execution = {
                "timestamp": start_time.isoformat(),
                "duration": execution_time,
                "status": "success",
                "stats": stats
            }
            
        except Exception as e:
            error_msg = f"Erro na execução agendada: {e}"
            self.log_scheduler_activity(error_msg, "ERROR")
            
            self.last_execution = {
                "timestamp": start_time.isoformat(),
                "duration": (datetime.now() - start_time).total_seconds(),
                "status": "error",
                "error": str(e)
            }
        
        finally:
            self.is_running = False
    
    def setup_schedule(self):
        """Configura o agendamento baseado nas configurações"""
        schedule.clear()  # Limpar agendamentos anteriores
        
        if not self.config.get("enabled", True):
            self.log_scheduler_activity("Agendador desabilitado")
            return
        
        if self.config.get("use_interval", True):
            # Usar intervalo em horas
            interval_hours = self.config.get("interval_hours", 6)
            schedule.every(interval_hours).hours.do(self.run_crawler_job)
            self.log_scheduler_activity(f"Agendado para executar a cada {interval_hours} horas")
        else:
            # Usar horários específicos
            schedule_times = self.config.get("schedule_times", ["06:00", "12:00", "18:00"])
            for time_str in schedule_times:
                schedule.every().day.at(time_str).do(self.run_crawler_job)
            self.log_scheduler_activity(f"Agendado para executar nos horários: {', '.join(schedule_times)}")
    
    def start_scheduler(self):
        """Inicia o agendador em uma thread separada"""
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.log_scheduler_activity("Agendador já está em execução")
            return
        
        self.setup_schedule()
        
        # Executar na inicialização se configurado
        if self.config.get("run_on_startup", False):
            self.log_scheduler_activity("Executando crawler na inicialização")
            threading.Thread(target=self.run_crawler_job, daemon=True).start()
        
        # Iniciar thread do agendador
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        self.log_scheduler_activity("Agendador iniciado com sucesso")
    
    def _run_scheduler(self):
        """Loop principal do agendador"""
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Verificar a cada minuto
            except Exception as e:
                self.log_scheduler_activity(f"Erro no loop do agendador: {e}", "ERROR")
                time.sleep(60)
    
    def stop_scheduler(self):
        """Para o agendador"""
        schedule.clear()
        self.log_scheduler_activity("Agendador parado")
    
    def get_status(self):
        """Retorna o status atual do agendador"""
        next_run = schedule.next_run()
        
        return {
            "enabled": self.config.get("enabled", True),
            "is_running": self.is_running,
            "last_execution": self.last_execution,
            "next_run": next_run.isoformat() if next_run else None,
            "scheduled_jobs": len(schedule.jobs),
            "config": self.config
        }
    
    def update_config(self, new_config: dict):
        """Atualiza configurações do agendador"""
        self.config.update(new_config)
        self.save_config()
        
        # Reconfigurar agendamento
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.setup_schedule()
        
        self.log_scheduler_activity("Configuração atualizada")
    
    def force_run(self):
        """Força execução imediata do crawler"""
        self.log_scheduler_activity("Execução forçada solicitada")
        threading.Thread(target=self.run_crawler_job, daemon=True).start()

# Instância global do agendador
scheduler_instance = CrawlerScheduler()

def main():
    """Função principal para executar o agendador"""
    import argparse
    
    parser = argparse.ArgumentParser(description="TabNews Crawler Scheduler")
    parser.add_argument("--start", action="store_true", help="Iniciar o agendador")
    parser.add_argument("--stop", action="store_true", help="Parar o agendador")
    parser.add_argument("--status", action="store_true", help="Mostrar status")
    parser.add_argument("--run-now", action="store_true", help="Executar crawler agora")
    parser.add_argument("--config", help="Arquivo de configuração JSON")
    parser.add_argument("--interval", type=int, help="Intervalo em horas")
    parser.add_argument("--quiet", action="store_true", help="Modo silencioso")
    
    args = parser.parse_args()
    
    if args.config:
        # Carregar configuração personalizada
        try:
            with open(args.config, 'r', encoding='utf-8') as f:
                custom_config = json.load(f)
                scheduler_instance.update_config(custom_config)
        except Exception as e:
            print(f"Erro ao carregar configuração: {e}")
            return
    
    if args.interval:
        scheduler_instance.update_config({"interval_hours": args.interval})
    
    if args.quiet:
        scheduler_instance.update_config({"quiet_mode": True})
    
    if args.run_now:
        print("🚀 Executando crawler imediatamente...")
        scheduler_instance.force_run()
        return
    
    if args.status:
        status = scheduler_instance.get_status()
        print("📊 Status do Agendador:")
        print(json.dumps(status, indent=2, ensure_ascii=False, default=str))
        return
    
    if args.stop:
        scheduler_instance.stop_scheduler()
        print("⏹️ Agendador parado")
        return
    
    if args.start:
        print("🚀 Iniciando agendador do TabNews Crawler...")
        scheduler_instance.start_scheduler()
        
        try:
            # Manter o programa rodando
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n⏹️ Parando agendador...")
            scheduler_instance.stop_scheduler()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()