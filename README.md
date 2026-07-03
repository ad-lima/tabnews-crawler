# 🚀 TabNews Crawler & Analyzer

Sistema completo e profissional para capturar, armazenar, agendar, analisar e visualizar publicações do tipo **PITCH** do **TabNews**. O projeto auxilia na identificação de tendências tecnológicas, ideias de SaaS e oportunidades de negócios por meio de uma interface moderna e relatórios automatizados.

---

## 📊 Arquitetura do Sistema

O projeto adota uma arquitetura híbrida e modular que combina a facilidade de scripts Python com o ecossistema robusto do Prisma ORM (via Node.js) para gerenciamento de banco de dados, além de oferecer suporte tradicional com SQLAlchemy.

```mermaid
graph TD
    subgraph TabNews API
        API[TabNews REST API]
    end

    subgraph Crawler Engine
        TC[tabnews_crawler.py - SQLAlchemy]
        TCP[tabnews_crawler_prisma.py - Prisma Adapter]
        SC[scheduler.py - Agendador]
    end

    subgraph Data & Storage
        JSON[data/pitch_posts.json]
        CSV[data/pitch_posts.csv]
        SQL[database.py - SQLAlchemy SQLite/PostgreSQL]
        NodePrisma[prisma-operations.js - Prisma Client]
        Redis[Redis Cache / Rate Limiting]
    end

    subgraph Analytics
        RA[ranking_analyzer.py]
    end

    subgraph Presentation
        Web[web_interface.py - Flask Server]
        Dash[Web Dashboard]
    end

    API -->|Crawl JSON| TC
    API -->|Crawl JSON| TCP
    SC -->|Garante Execuções| TCP
    
    TC -->|Salva| JSON
    TC -->|Salva| SQL
    
    TCP -->|Invoca Subprocesso| NodePrisma
    NodePrisma -->|Salva| PostgreSQL[(PostgreSQL DB)]
    
    JSON -->|Analisa| RA
    SQL -->|Analisa| RA
    
    RA -->|Gera Rankings & CSV| CSV
    RA -->|Gera Relatórios| RA_REP[data/ranking.json & summary.txt]
    
    Web -->|Consome Dados| JSON
    Web -->|Acelera com Cache| Redis
    Web -->|Visualiza| Dash
```

### Principais Componentes:
1. **Core Crawlers (Duplo Suporte)**:
   - **Padrão (`tabnews_crawler.py`)**: Crawler em Python puro que busca posts e armazena localmente em formato JSON ou via SQLAlchemy tradicional no banco de dados.
   - **Prisma (`tabnews_crawler_prisma.py`)**: Crawler que utiliza um adaptador customizado para enviar dados diretamente ao banco utilizando o Prisma Client.
2. **Prisma Adapter Bridge**:
   - `prisma_adapter.py` atua como um wrapper em Python que executa scripts Node.js (`prisma-operations.js`) em segundo plano, enviando dados estruturados em JSON para persistência rápida no banco de dados com a segurança de tipos do Prisma.
3. **Agendador Robusto (`scheduler.py`)**:
   - Serviço em background que executa o crawler automaticamente em intervalos definidos (ex: a cada 6 horas) ou em horários específicos configurados no arquivo `scheduler_config.json`. Os logs e métricas de cada rodada do agendador são salvos diretamente no banco de dados.
4. **Analisador de Dados (`ranking_analyzer.py`)**:
   - Aplica pesos configuráveis (Tabcoins, número de comentários e recência) para ranquear os melhores pitches. Contém um motor de análise semântica que detecta tendências do mercado de tecnologia e propõe sugestões de negócios/SaaS inovadores baseados nos tópicos em alta.
5. **Dashboard Web (`web_interface.py`)**:
   - Interface web responsiva em Flask com suporte a cache Redis, busca textual avançada (incluindo tratamento de sinônimos de Inteligência Artificial), listagem de posts ranqueados, visualização de gráficos de tendências e ideias de negócios sugeridas.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem Principal**: Python 3.10+
- **Framework Web**: Flask (Jinja2 para templates dinâmicos)
- **Persistência & ORM**: PostgreSQL, SQLAlchemy, Prisma ORM (Node.js)
- **Cache & Rate Limit**: Redis (Flask-Caching e Flask-Limiter)
- **Agendamento**: Schedule, Threading em Python
- **Logging**: Loguru (Console e arquivo local)

---

## 📁 Estrutura de Arquivos

```
tabnews-crawler/
├── main.py                    # CLI principal unificado do sistema
├── tabnews_crawler.py         # Crawler básico baseado em SQLAlchemy/JSON
├── tabnews_crawler_prisma.py  # Crawler baseado no adaptador Prisma
├── prisma_adapter.py          # Adaptador Python para chamar operações do Prisma
├── prisma-operations.js       # Script Node.js executado pelo adaptador Prisma
├── prisma-config.js           # Inicialização e conexões do Prisma Client
├── scheduler.py               # Agendador de tarefas em background
├── scheduler_config.json      # Arquivo de configuração do agendador
├── ranking_analyzer.py        # Motor de inteligência de negócios, ranking e tendências
├── data_manager.py            # Manipulação de arquivos locais (JSON, CSV, backups)
├── database.py                # Gerenciador de conexão com SQLAlchemy
├── models.py                  # Modelos SQL para SQLAlchemy
├── config.py                  # Definições de configurações (Dev, Teste, Prod)
├── dev_config.py              # Utilitário para monitoramento e live-reload em desenvolvimento
├── init.sql                   # Estrutura inicial do banco PostgreSQL
├── requirements.txt           # Dependências de bibliotecas Python
├── .env.example               # Template de variáveis de ambiente do projeto
├── test_integration.py        # Script de testes de integração da ponte Prisma
└── templates/                 # Páginas da interface web
    ├── base.html              # Layout principal da página
    ├── index.html             # Painel inicial de posts com busca e paginação
    ├── ranking.html           # Página de listagem dos melhores Pitches ranqueados
    ├── trends.html            # Análise visual de tendências e termos recorrentes
    └── suggestions.html       # Sugestões de ideias SaaS geradas a partir das análises
```

---

## 🚀 Instalação e Configuração

### 1. Pré-requisitos
- Python 3.10 ou superior instalado.
- Node.js instalado (caso utilize o crawler baseado em Prisma).
- Instância do PostgreSQL e Redis rodando localmente ou na nuvem.

### 2. Instalar dependências de Python
No diretório do projeto, execute:
```bash
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente
Crie um arquivo `.env` a partir do template `.env.example`:
```bash
cp .env.example .env
```
Edite o arquivo `.env` com suas credenciais de banco de dados (DATABASE_URL), configurações do Redis, chaves de email para newsletter e limites do crawler.

### 4. Configurar e Gerar o Prisma (Caso utilize o Prisma Adapter)
Certifique-se de que as dependências do Node.js estejam instaladas e execute a geração do client do Prisma (geralmente localizadas no diretório raiz do ecossistema do projeto):
```bash
# Na pasta onde reside o package.json / prisma schema do projeto principal
npm install
npx prisma generate
```

### 5. Inicializar o Banco de Dados
Para criar as tabelas necessárias no PostgreSQL via SQLAlchemy (se usando a via tradicional):
```bash
python main.py --init
```

### 6. Executar Testes de Integração
Para garantir que a ponte de comunicação Python -> Node.js -> Prisma está operando corretamente:
```bash
python test_integration.py
```

---

## 📋 Comandos e Uso do Sistema

### 1. CLI Principal (`main.py`)
O arquivo `main.py` serve como a central de comandos do projeto.

```bash
# Inicializar tabelas do banco de dados
python main.py --init

# Executar o crawler para buscar posts do TabNews (ex: limitar a 10 páginas)
python main.py --crawl --pages 10

# Executar a análise de rankings e tendências com base nos dados capturados
python main.py --analyze

# Exportar relatórios gerados para CSV, backups locais e resumo txt
python main.py --export

# Iniciar a interface Web Flask em modo de desenvolvimento (Live-Reload)
python main.py --web

# Verificar o status dos dados existentes e conexões de rede/banco
python main.py --status

# Executar diagnóstico de saúde do sistema
python main.py --health
```

### 2. Executar Crawler via Prisma
Para executar o crawler que faz uso do ORM Prisma:
```bash
python tabnews_crawler_prisma.py
```

### 3. Gerenciamento do Agendador (`scheduler.py`)
Você pode inicializar o agendador automático para coletar posts de forma recorrente sem intervenção manual.

```bash
# Iniciar o agendador na thread principal (bloqueia o terminal)
python scheduler.py --start

# Iniciar o agendador definindo um intervalo customizado de 4 horas
python scheduler.py --start --interval 4

# Executar uma rodada imediata de sincronização do crawler agora
python scheduler.py --run-now

# Visualizar o status do agendador (última execução, próxima execução, tarefas pendentes)
python scheduler.py --status
```

---

## 🌐 Interface Web e APIs

A interface web está disponível por padrão em `http://localhost:5000` após rodar `python main.py --web`.

### Rotas de visualização:
- `http://localhost:5000/` - Dashboard principal contendo busca interativa de posts com relevância focada em ideias SaaS e IA.
- `http://localhost:5000/ranking` - Visualização do ranking ponderado por Tabcoins, comentários e idade do post.
- `http://localhost:5000/trends` - Gráficos e nuvem de termos de tecnologias em alta no TabNews.
- `http://localhost:5000/suggestions` - Recomendações estratégicas de novos produtos baseados nas dores mapeadas.

### Endpoints da API JSON:
- `GET /api/posts` - Retorna lista de posts com suporte aos filtros: `q` (busca textual), `page`, `limit` e `sort` (ordenar por `tabcoins`, `comments` ou `date`).
- `GET /api/ranking` - Retorna o ranking calculado dos melhores pitches.
- `GET /api/trends` - Métricas de palavras-chave, tecnologias em destaque e volume de postagens por período.
- `GET /api/suggestions` - Sugestões de ideias SaaS geradas dinamicamente.
- `GET /api/stats` - Estatísticas gerais acumuladas do crawler.
- `GET /init-newsletter` - Inicializa tabelas e rotinas para o módulo adicional de newsletter e emails semanais.

---

## 🔧 Variáveis de Ambiente Principais

A tabela abaixo descreve as configurações fundamentais do arquivo `.env`:

| Variável | Descrição | Padrão |
| :--- | :--- | :--- |
| `DATABASE_URL` | URL de conexão com o banco de dados PostgreSQL | `postgresql://username:password@localhost:5432/db` |
| `REDIS_URL` | String de conexão para o Redis (Cache/Limiter) | `redis://localhost:6379/0` |
| `FLASK_ENV` | Modo de ambiente da aplicação | `development` |
| `CRAWLER_MAX_PAGES`| Limite máximo padrão de páginas a serem buscadas | `50` |
| `CRAWLER_INTERVAL_MINUTES` | Intervalo em minutos de atualização do crawler | `60` |
| `SMTP_SERVER` / `SMTP_PORT`| Configuração do servidor de envio de emails | `smtp.gmail.com` / `587` |
| `SENTRY_DSN` | Monitoramento e captura automática de erros (Opcional) | `-` |

---

## 🚨 Solução de Problemas comuns

#### 1. Erro de conexão com o Banco de Dados
- Certifique-se de que o serviço do PostgreSQL está ativado e aceitando conexões na porta especificada no `.env`.
- Verifique se as credenciais do `DATABASE_URL` estão corretas.

#### 2. Erros no Prisma Client (Prisma Python Bridge)
- O Prisma Adapter executa comandos Node.js. Certifique-se de que o comando `node` está acessível no PATH do seu sistema operacional.
- Caso receba erros de módulo não encontrado (`Cannot find module '@prisma/client'`), execute `npm install` no diretório onde as configurações de Node.js estão localizadas para baixar as dependências corretas.

#### 3. Conexão Recusada no Redis
- Se não possuir Redis local, configure o `CACHE_TYPE` para `simple` no arquivo `config.py` para rodar o cache em memória, ou instale e inicie o Redis:
  ```bash
  # Windows (via WSL ou executável local)
  redis-server
  ```

#### 4. Erros de codificação (Encoding UTF-8) no terminal Windows
- Caso ocorram problemas de encoding ao rodar scripts Python com caracteres especiais no Powershell, defina o console para UTF-8:
  ```powershell
  $OutputEncoding = [System.Text.Encoding]::UTF8
  ```