import subprocess
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any

class PrismaAdapter:
    """Adapter para integrar Python com Prisma via Node.js"""
    
    def __init__(self):
        self.node_script_path = os.path.join(os.path.dirname(__file__), 'prisma-operations.js')
        self.ensure_node_script_exists()
    
    def ensure_node_script_exists(self):
        """Cria o script Node.js se não existir"""
        if not os.path.exists(self.node_script_path):
            self.create_node_operations_script()
    
    def create_node_operations_script(self):
        """Cria o script Node.js para operações do Prisma"""
        script_content = '''
const { prisma } = require('./prisma-config');

async function executeOperation(operation, data) {
  try {
    let result;
    
    switch (operation) {
      case 'createPost':
        result = await prisma.clPost.create({ data });
        break;
      
      case 'updatePost':
        result = await prisma.clPost.update({
          where: { id: data.id },
          data: data.updateData
        });
        break;
      
      case 'findPost':
        result = await prisma.clPost.findUnique({
          where: { id: data.id }
        });
        break;
      
      case 'findManyPosts':
        result = await prisma.clPost.findMany({
          where: data.where || {},
          orderBy: data.orderBy || { publishedAt: 'desc' },
          take: data.take || undefined,
          skip: data.skip || undefined
        });
        break;
      
      case 'createRanking':
        result = await prisma.clRanking.create({ data });
        break;
      
      case 'createCrawlerLog':
        result = await prisma.clCrawlerLog.create({ data });
        break;
      
      case 'createCrawlerStats':
        result = await prisma.clCrawlerStats.create({ data });
        break;
      
      case 'upsertCrawlerStats':
        result = await prisma.clCrawlerStats.upsert({
          where: { date: data.date },
          update: data.updateData,
          create: data.createData
        });
        break;
      
      case 'deleteOldRankings':
        result = await prisma.clRanking.deleteMany({
          where: {
            rankingType: data.rankingType,
            calculatedAt: {
              lt: data.beforeDate
            }
          }
        });
        break;
      
      default:
        throw new Error(`Operação não suportada: ${operation}`);
    }
    
    console.log(JSON.stringify({ success: true, data: result }));
  } catch (error) {
    console.log(JSON.stringify({ success: false, error: error.message }));
  } finally {
    await prisma.$disconnect();
  }
}

// Ler argumentos da linha de comando
const args = process.argv.slice(2);
if (args.length < 2) {
  console.log(JSON.stringify({ success: false, error: 'Argumentos insuficientes' }));
  process.exit(1);
}

const operation = args[0];
const data = JSON.parse(args[1]);

executeOperation(operation, data);
'''
        
        with open(self.node_script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
    
    def _execute_node_operation(self, operation: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Executa uma operação via Node.js"""
        try:
            cmd = ['node', self.node_script_path, operation, json.dumps(data, default=str)]
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.dirname(__file__))
            
            if result.returncode != 0:
                raise Exception(f"Erro ao executar operação: {result.stderr}")
            
            response = json.loads(result.stdout)
            if not response.get('success'):
                raise Exception(f"Erro na operação: {response.get('error')}")
            
            return response.get('data')
        except Exception as e:
            raise Exception(f"Erro ao executar operação {operation}: {str(e)}")
    
    def create_post(self, post_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria um novo post"""
        # Converter datetime para string ISO
        if 'createdAt' in post_data and isinstance(post_data['createdAt'], datetime):
            post_data['createdAt'] = post_data['createdAt'].isoformat()
        if 'updatedAt' in post_data and isinstance(post_data['updatedAt'], datetime):
            post_data['updatedAt'] = post_data['updatedAt'].isoformat()
        if 'publishedAt' in post_data and isinstance(post_data['publishedAt'], datetime):
            post_data['publishedAt'] = post_data['publishedAt'].isoformat()
        
        return self._execute_node_operation('createPost', post_data)
    
    def update_post(self, post_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Atualiza um post existente"""
        # Converter datetime para string ISO
        if 'updatedAt' in update_data and isinstance(update_data['updatedAt'], datetime):
            update_data['updatedAt'] = update_data['updatedAt'].isoformat()
        
        data = {
            'id': post_id,
            'updateData': update_data
        }
        return self._execute_node_operation('updatePost', data)
    
    def find_post(self, post_id: str) -> Optional[Dict[str, Any]]:
        """Busca um post pelo ID"""
        data = {'id': post_id}
        return self._execute_node_operation('findPost', data)
    
    def find_posts(self, where: Dict[str, Any] = None, order_by: Dict[str, str] = None, 
                   take: int = None, skip: int = None) -> List[Dict[str, Any]]:
        """Busca múltiplos posts"""
        data = {
            'where': where or {},
            'orderBy': order_by or {'publishedAt': 'desc'},
            'take': take,
            'skip': skip
        }
        return self._execute_node_operation('findManyPosts', data)
    
    def create_ranking(self, ranking_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria um novo ranking"""
        return self._execute_node_operation('createRanking', ranking_data)
    
    def create_crawler_log(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria um log do crawler"""
        if 'timestamp' in log_data and isinstance(log_data['timestamp'], datetime):
            log_data['timestamp'] = log_data['timestamp'].isoformat()
        
        return self._execute_node_operation('createCrawlerLog', log_data)
    
    def create_crawler_stats(self, stats_data: Dict[str, Any]) -> Dict[str, Any]:
        """Cria estatísticas do crawler"""
        if 'date' in stats_data and isinstance(stats_data['date'], datetime):
            stats_data['date'] = stats_data['date'].date().isoformat()
        
        return self._execute_node_operation('createCrawlerStats', stats_data)
    
    def upsert_crawler_stats(self, date: datetime, update_data: Dict[str, Any], 
                           create_data: Dict[str, Any]) -> Dict[str, Any]:
        """Atualiza ou cria estatísticas do crawler"""
        data = {
            'date': date.date().isoformat(),
            'updateData': update_data,
            'createData': create_data
        }
        return self._execute_node_operation('upsertCrawlerStats', data)
    
    def delete_old_rankings(self, ranking_type: str, before_date: datetime) -> Dict[str, Any]:
        """Remove rankings antigos"""
        data = {
            'rankingType': ranking_type,
            'beforeDate': before_date.isoformat()
        }
        return self._execute_node_operation('deleteOldRankings', data)

# Instância global do adapter
prisma_adapter = PrismaAdapter()