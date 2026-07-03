"""
Sistema de ranking e análise das ideias do TabNews
"""

import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
from collections import Counter
import re
from config import Config
from data_manager import DataManager


class RankingAnalyzer:
    def __init__(self):
        self.data_manager = DataManager()
        self.posts = []
        self.keywords_tech = [
            'react', 'vue', 'angular', 'javascript', 'python', 'java', 'node',
            'api', 'backend', 'frontend', 'mobile', 'app', 'web', 'saas',
            'AI', 'machine learning', 'blockchain', 'crypto', 'nft',
            'cloud', 'aws', 'docker', 'kubernetes', 'microservices',
            'database', 'sql', 'nosql', 'mongodb', 'postgresql'
        ]
        
        self.keywords_business = [
            'startup', 'negócio', 'business', 'monetização', 'revenue',
            'freemium', 'subscription', 'marketplace', 'plataforma',
            'e-commerce', 'fintech', 'edtech', 'healthtech', 'proptech',
            'b2b', 'b2c', 'mvp', 'produto', 'usuário', 'cliente'
        ]
    
    def load_data(self) -> List[Dict]:
        """
        Carrega os dados dos posts
        """
        self.posts = self.data_manager.load_from_json()
        return self.posts
    
    def calculate_post_score(self, post: Dict) -> float:
        """
        Calcula o score de um post baseado em múltiplos fatores
        """
        # Fatores básicos
        tabcoins = post.get('tabcoins', 0)
        comments = post.get('children_deep_count', 0)
        
        # Fator temporal (posts mais recentes têm peso maior)
        published_at = post.get('published_at', '')
        time_factor = self._calculate_time_factor(published_at)
        
        # Fator de engajamento (comentários vs tabcoins)
        engagement_factor = self._calculate_engagement_factor(tabcoins, comments)
        
        # Fator de qualidade do conteúdo
        content_factor = self._calculate_content_factor(post)
        
        # Cálculo final do score
        score = (
            tabcoins * Config.RANKING_WEIGHTS['tabcoins'] +
            comments * Config.RANKING_WEIGHTS['children_deep_count'] +
            time_factor * Config.RANKING_WEIGHTS['published_at'] +
            engagement_factor * 0.2 +
            content_factor * 0.3
        )
        
        return round(score, 2)
    
    def _calculate_time_factor(self, published_at: str) -> float:
        """
        Calcula fator temporal (posts mais recentes têm score maior)
        """
        if not published_at:
            return 0
        
        try:
            pub_date = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
            now = datetime.now(pub_date.tzinfo)
            days_ago = (now - pub_date).days
            
            # Score decresce com o tempo (máximo 100 para posts de hoje)
            if days_ago <= 7:
                return 100 - (days_ago * 5)  # Perda de 5 pontos por dia na primeira semana
            elif days_ago <= 30:
                return 65 - ((days_ago - 7) * 2)  # Perda de 2 pontos por dia no primeiro mês
            else:
                return max(0, 19 - ((days_ago - 30) * 0.5))  # Perda de 0.5 pontos por dia após um mês
        except:
            return 0
    
    def _calculate_engagement_factor(self, tabcoins: int, comments: int) -> float:
        """
        Calcula fator de engajamento baseado na relação tabcoins/comentários
        """
        if tabcoins == 0 and comments == 0:
            return 0
        
        # Relação ideal: 1 comentário para cada 3-5 tabcoins
        if tabcoins > 0:
            ratio = comments / tabcoins
            if 0.2 <= ratio <= 0.4:  # Relação ideal
                return 20
            elif 0.1 <= ratio <= 0.6:  # Relação boa
                return 15
            else:
                return 10
        else:
            # Só comentários, sem tabcoins (pode indicar polêmica)
            return 5 if comments > 0 else 0
    
    def _calculate_content_factor(self, post: Dict) -> float:
        """
        Calcula fator de qualidade do conteúdo
        """
        title = post.get('title', '').lower()
        body = post.get('body', '').lower()
        content = f"{title} {body}"
        
        score = 0
        
        # Tamanho do conteúdo (posts muito curtos ou muito longos perdem pontos)
        body_length = len(body)
        if 200 <= body_length <= 2000:
            score += 15
        elif 100 <= body_length <= 3000:
            score += 10
        else:
            score += 5
        
        # Presença de palavras-chave técnicas
        tech_keywords_found = 0
        for keyword in self.keywords_tech:
            if keyword == 'AI':
                # Tratamento especial unificado para inteligência artificial com limite de palavra
                if re.search(r'\b(ia|ai|inteligênc?ia\s+artificial|artificial\s+intelligence)\b', content):
                    tech_keywords_found += 1
            else:
                if re.search(rf'\b{re.escape(keyword)}\b', content):
                    tech_keywords_found += 1
        score += min(tech_keywords_found * 3, 15)
        
        # Presença de palavras-chave de negócio
        business_keywords_found = sum(
            1 for keyword in self.keywords_business
            if re.search(rf'\b{re.escape(keyword)}\b', content)
        )
        score += min(business_keywords_found * 2, 10)
        
        # Presença de links (indica referências/demos)
        links_count = len(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', content))
        score += min(links_count * 5, 15)
        
        # Estrutura do texto (presença de listas, títulos, etc.)
        if '##' in body or '- ' in body or '* ' in body:
            score += 10
        
        return score
    
    def generate_ranking(self) -> List[Dict]:
        """
        Gera ranking dos posts com scores calculados
        """
        if not self.posts:
            self.load_data()
        
        # Calcular scores para todos os posts
        ranked_posts = []
        for post in self.posts:
            post_with_score = post.copy()
            post_with_score['score'] = self.calculate_post_score(post)
            ranked_posts.append(post_with_score)
        
        # Ordenar por score (maior para menor)
        ranked_posts.sort(key=lambda x: x['score'], reverse=True)
        
        # Adicionar posição no ranking
        for i, post in enumerate(ranked_posts, 1):
            post['ranking_position'] = i
        
        return ranked_posts
    
    def analyze_trends(self) -> Dict:
        """
        Analisa tendências nas ideias
        """
        if not self.posts:
            self.load_data()
        
        # Análise de palavras-chave mais frequentes
        all_content = []
        for post in self.posts:
            title = post.get('title', '').lower()
            body = post.get('body', '').lower()
            all_content.append(f"{title} {body}")
        
        content_text = ' '.join(all_content)
        
        # Contar tecnologias mencionadas
        tech_mentions = {}
        for keyword in self.keywords_tech:
            if keyword == 'AI':
                ai_pattern = re.compile(r'\b(ia|ai|inteligênc?ia\s+artificial|artificial\s+intelligence)\b', re.IGNORECASE)
                count = len(ai_pattern.findall(content_text))
            else:
                pattern = re.compile(rf'\b{re.escape(keyword)}\b', re.IGNORECASE)
                count = len(pattern.findall(content_text))
            if count > 0:
                tech_mentions[keyword] = count
        
        # Contar conceitos de negócio
        business_mentions = {}
        for keyword in self.keywords_business:
            pattern = re.compile(rf'\b{re.escape(keyword)}\b', re.IGNORECASE)
            count = len(pattern.findall(content_text))
            if count > 0:
                business_mentions[keyword] = count
        
        # Análise temporal
        posts_by_month = {}
        for post in self.posts:
            published_at = post.get('published_at', '')
            if published_at:
                try:
                    date = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                    month_key = date.strftime('%Y-%m')
                    posts_by_month[month_key] = posts_by_month.get(month_key, 0) + 1
                except:
                    pass
        
        # Análise de autores mais ativos
        authors = [post.get('owner_username', '') for post in self.posts]
        top_authors = Counter(authors).most_common(10)
        
        return {
            'tech_trends': dict(sorted(tech_mentions.items(), key=lambda x: x[1], reverse=True)[:10]),
            'business_trends': dict(sorted(business_mentions.items(), key=lambda x: x[1], reverse=True)[:10]),
            'posts_by_month': posts_by_month,
            'top_authors': top_authors,
            'total_posts': len(self.posts),
            'avg_tabcoins': sum(post.get('tabcoins', 0) for post in self.posts) / len(self.posts) if self.posts else 0,
            'avg_comments': sum(post.get('children_deep_count', 0) for post in self.posts) / len(self.posts) if self.posts else 0
        }
    
    def suggest_ideas(self, trends: Dict = None) -> List[Dict]:
        """
        Sugere novas ideias baseadas nas tendências identificadas
        """
        if trends is None:
            trends = self.analyze_trends()
        
        suggestions = []
        
        # Sugestões baseadas em tecnologias populares
        top_techs = list(trends['tech_trends'].keys())[:5]
        for tech in top_techs:
            suggestions.append({
                'category': 'Tecnologia',
                'idea': f"Ferramenta/SaaS focada em {tech}",
                'description': f"Desenvolver uma solução que aproveite a popularidade de {tech} na comunidade",
                'confidence': 'Alta',
                'based_on': f"Tecnologia mencionada {trends['tech_trends'][tech]} vezes"
            })
        
        # Sugestões baseadas em lacunas identificadas
        common_problems = [
            "Gestão de projetos para desenvolvedores",
            "Ferramenta de documentação automática",
            "Plataforma de mentoria tech",
            "Sistema de code review colaborativo",
            "Marketplace de componentes reutilizáveis"
        ]
        
        for problem in common_problems:
            suggestions.append({
                'category': 'Lacuna de Mercado',
                'idea': problem,
                'description': f"Solução para {problem.lower()} - área com potencial identificado",
                'confidence': 'Média',
                'based_on': 'Análise de lacunas no mercado'
            })
        
        # Sugestões baseadas em combinações de tecnologias
        if len(top_techs) >= 2:
            tech1, tech2 = top_techs[0], top_techs[1]
            suggestions.append({
                'category': 'Inovação',
                'idea': f"Integração {tech1} + {tech2}",
                'description': f"Ferramenta que combine {tech1} e {tech2} para resolver problemas específicos",
                'confidence': 'Média',
                'based_on': f"Combinação das tecnologias mais mencionadas"
            })
        
        return suggestions
    
    def save_ranking(self, ranked_posts: List[Dict]) -> str:
        """
        Salva o ranking em arquivo JSON
        """
        ranking_file = os.path.join(Config.DATA_DIR, Config.RANKING_FILE)
        
        ranking_data = {
            'generated_at': datetime.now().isoformat(),
            'total_posts': len(ranked_posts),
            'ranking': ranked_posts
        }
        
        with open(ranking_file, 'w', encoding='utf-8') as f:
            json.dump(ranking_data, f, ensure_ascii=False, indent=2)
        
        return ranking_file
    
    def generate_report(self) -> str:
        """
        Gera relatório completo de análise
        """
        # Gerar ranking
        ranked_posts = self.generate_ranking()
        
        # Analisar tendências
        trends = self.analyze_trends()
        
        # Gerar sugestões
        suggestions = self.suggest_ideas(trends)
        
        # Salvar ranking
        self.save_ranking(ranked_posts)
        
        # Gerar relatório em texto
        report_file = os.path.join(Config.DATA_DIR, 'analysis_report.txt')
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("RELATÓRIO DE ANÁLISE - IDEIAS PITCH TABNEWS\n")
            f.write("=" * 80 + "\n")
            f.write(f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            
            # Top 10 ranking
            f.write("🏆 TOP 10 IDEIAS (POR SCORE)\n")
            f.write("-" * 50 + "\n")
            for i, post in enumerate(ranked_posts[:10], 1):
                f.write(f"{i:2d}. {post.get('title', 'Sem título')} (Score: {post.get('score', 0)})\n")
                f.write(f"     Tabcoins: {post.get('tabcoins', 0)} | Comentários: {post.get('children_deep_count', 0)}\n")
                f.write(f"     URL: {post.get('url', '')}\n\n")
            
            # Tendências tecnológicas
            f.write("📈 TENDÊNCIAS TECNOLÓGICAS\n")
            f.write("-" * 50 + "\n")
            for tech, count in list(trends['tech_trends'].items())[:10]:
                f.write(f"• {tech}: {count} menções\n")
            f.write("\n")
            
            # Tendências de negócio
            f.write("💼 TENDÊNCIAS DE NEGÓCIO\n")
            f.write("-" * 50 + "\n")
            for business, count in list(trends['business_trends'].items())[:10]:
                f.write(f"• {business}: {count} menções\n")
            f.write("\n")
            
            # Sugestões de ideias
            f.write("💡 SUGESTÕES DE NOVAS IDEIAS\n")
            f.write("-" * 50 + "\n")
            for suggestion in suggestions[:10]:
                f.write(f"• {suggestion['idea']} ({suggestion['category']})\n")
                f.write(f"  {suggestion['description']}\n")
                f.write(f"  Confiança: {suggestion['confidence']} | Base: {suggestion['based_on']}\n\n")
        
        return report_file


def main():
    """
    Função principal para executar a análise
    """
    analyzer = RankingAnalyzer()
    
    # Carregar dados
    posts = analyzer.load_data()
    
    if not posts:
        print("❌ Nenhum dado encontrado. Execute o crawler primeiro.")
        return
    
    print(f"📊 Analisando {len(posts)} posts...")
    
    # Gerar relatório completo
    report_file = analyzer.generate_report()
    
    print(f"✅ Análise concluída!")
    print(f"📋 Relatório salvo em: {report_file}")
    print(f"📊 Ranking salvo em: {os.path.join(Config.DATA_DIR, Config.RANKING_FILE)}")


if __name__ == "__main__":
    main()