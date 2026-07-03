-- Inicialização do banco de dados para o My Crawler - TabNews
-- Este arquivo é executado automaticamente quando o container PostgreSQL é criado

-- Criar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Tabela de posts do TabNews
CREATE TABLE IF NOT EXISTS posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tabnews_id VARCHAR(50) UNIQUE NOT NULL,
    title TEXT NOT NULL,
    content TEXT,
    author VARCHAR(100) NOT NULL,
    url TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    tabcoins INTEGER DEFAULT 0,
    children_deep_count INTEGER DEFAULT 0,
    score DECIMAL(10, 4) DEFAULT 0.0,
    rank_position INTEGER,
    crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Índices para otimização
    CONSTRAINT posts_tabnews_id_key UNIQUE (tabnews_id)
);

-- Tabela de rankings históricos
CREATE TABLE IF NOT EXISTS rankings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    post_id UUID REFERENCES posts(id) ON DELETE CASCADE,
    rank_position INTEGER NOT NULL,
    score DECIMAL(10, 4) NOT NULL,
    tabcoins INTEGER NOT NULL,
    children_deep_count INTEGER NOT NULL,
    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ranking_date DATE NOT NULL DEFAULT CURRENT_DATE,
    
    -- Índice composto para consultas por data e posição
    CONSTRAINT rankings_unique_post_date UNIQUE (post_id, ranking_date)
);

-- Tabela de estatísticas diárias
CREATE TABLE IF NOT EXISTS daily_stats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stat_date DATE NOT NULL DEFAULT CURRENT_DATE,
    total_posts INTEGER NOT NULL DEFAULT 0,
    new_posts INTEGER NOT NULL DEFAULT 0,
    total_authors INTEGER NOT NULL DEFAULT 0,
    new_authors INTEGER NOT NULL DEFAULT 0,
    avg_tabcoins DECIMAL(10, 2) DEFAULT 0.0,
    avg_children_count DECIMAL(10, 2) DEFAULT 0.0,
    top_post_id UUID REFERENCES posts(id),
    top_post_score DECIMAL(10, 4) DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Garantir uma entrada por data
    CONSTRAINT daily_stats_unique_date UNIQUE (stat_date)
);

-- Tabela de logs do sistema
CREATE TABLE IF NOT EXISTS system_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    level VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    module VARCHAR(100),
    function_name VARCHAR(100),
    line_number INTEGER,
    extra_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de execuções do crawler
CREATE TABLE IF NOT EXISTS crawler_executions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) NOT NULL DEFAULT 'running', -- running, completed, failed
    posts_processed INTEGER DEFAULT 0,
    new_posts INTEGER DEFAULT 0,
    updated_posts INTEGER DEFAULT 0,
    errors_count INTEGER DEFAULT 0,
    duration_seconds INTEGER,
    error_message TEXT,
    execution_details JSONB
);

-- Tabela de health checks
CREATE TABLE IF NOT EXISTS health_checks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    check_type VARCHAR(50) NOT NULL, -- database, redis, crawler, system
    status VARCHAR(20) NOT NULL, -- healthy, warning, critical
    message TEXT,
    response_time_ms INTEGER,
    details JSONB,
    checked_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Criar índices para otimização de consultas

-- Índices para a tabela posts
CREATE INDEX IF NOT EXISTS idx_posts_author ON posts(author);
CREATE INDEX IF NOT EXISTS idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_crawled_at ON posts(crawled_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_score ON posts(score DESC);
CREATE INDEX IF NOT EXISTS idx_posts_tabcoins ON posts(tabcoins DESC);
CREATE INDEX IF NOT EXISTS idx_posts_title_gin ON posts USING gin(to_tsvector('portuguese', title));
CREATE INDEX IF NOT EXISTS idx_posts_content_gin ON posts USING gin(to_tsvector('portuguese', content));

-- Índices para a tabela rankings
CREATE INDEX IF NOT EXISTS idx_rankings_date ON rankings(ranking_date DESC);
CREATE INDEX IF NOT EXISTS idx_rankings_position ON rankings(rank_position);
CREATE INDEX IF NOT EXISTS idx_rankings_calculated_at ON rankings(calculated_at DESC);
CREATE INDEX IF NOT EXISTS idx_rankings_score ON rankings(score DESC);

-- Índices para a tabela daily_stats
CREATE INDEX IF NOT EXISTS idx_daily_stats_date ON daily_stats(stat_date DESC);
CREATE INDEX IF NOT EXISTS idx_daily_stats_created_at ON daily_stats(created_at DESC);

-- Índices para a tabela system_logs
CREATE INDEX IF NOT EXISTS idx_system_logs_level ON system_logs(level);
CREATE INDEX IF NOT EXISTS idx_system_logs_created_at ON system_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_system_logs_module ON system_logs(module);

-- Índices para a tabela crawler_executions
CREATE INDEX IF NOT EXISTS idx_crawler_executions_started_at ON crawler_executions(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_crawler_executions_status ON crawler_executions(status);
CREATE INDEX IF NOT EXISTS idx_crawler_executions_finished_at ON crawler_executions(finished_at DESC);

-- Índices para a tabela health_checks
CREATE INDEX IF NOT EXISTS idx_health_checks_type ON health_checks(check_type);
CREATE INDEX IF NOT EXISTS idx_health_checks_status ON health_checks(status);
CREATE INDEX IF NOT EXISTS idx_health_checks_checked_at ON health_checks(checked_at DESC);

-- Criar funções úteis

-- Função para atualizar o campo updated_at automaticamente
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger para atualizar updated_at na tabela posts
CREATE TRIGGER update_posts_updated_at 
    BEFORE UPDATE ON posts 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger para atualizar updated_at na tabela daily_stats
CREATE TRIGGER update_daily_stats_updated_at 
    BEFORE UPDATE ON daily_stats 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Função para calcular o score de um post (algoritmo similar ao Reddit)
CREATE OR REPLACE FUNCTION calculate_post_score(
    tabcoins INTEGER,
    children_count INTEGER,
    created_at TIMESTAMP WITH TIME ZONE
) RETURNS DECIMAL(10, 4) AS $$
DECLARE
    age_hours DECIMAL;
    score DECIMAL(10, 4);
BEGIN
    -- Calcular idade em horas
    age_hours := EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at)) / 3600.0;
    
    -- Algoritmo de score: (tabcoins + children_count) / (age_hours + 2)^1.8
    score := (tabcoins + children_count + 1) / POWER(age_hours + 2, 1.8);
    
    RETURN ROUND(score, 4);
END;
$$ LANGUAGE plpgsql;

-- Função para limpar logs antigos (manter apenas últimos 30 dias)
CREATE OR REPLACE FUNCTION cleanup_old_logs()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM system_logs 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '30 days';
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    -- Limpar health checks antigos (manter apenas últimos 7 dias)
    DELETE FROM health_checks 
    WHERE checked_at < CURRENT_TIMESTAMP - INTERVAL '7 days';
    
    -- Limpar execuções antigas do crawler (manter apenas últimos 90 dias)
    DELETE FROM crawler_executions 
    WHERE started_at < CURRENT_TIMESTAMP - INTERVAL '90 days';
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Função para obter estatísticas rápidas
CREATE OR REPLACE FUNCTION get_quick_stats()
RETURNS TABLE(
    total_posts BIGINT,
    total_authors BIGINT,
    avg_tabcoins DECIMAL,
    latest_post_date TIMESTAMP WITH TIME ZONE,
    last_crawler_run TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::BIGINT as total_posts,
        COUNT(DISTINCT author)::BIGINT as total_authors,
        ROUND(AVG(p.tabcoins), 2) as avg_tabcoins,
        MAX(p.created_at) as latest_post_date,
        MAX(ce.started_at) as last_crawler_run
    FROM posts p
    CROSS JOIN (
        SELECT MAX(started_at) as started_at 
        FROM crawler_executions 
        WHERE status = 'completed'
    ) ce;
END;
$$ LANGUAGE plpgsql;

-- Inserir dados iniciais se necessário
INSERT INTO daily_stats (stat_date, total_posts, new_posts, total_authors, new_authors)
VALUES (CURRENT_DATE, 0, 0, 0, 0)
ON CONFLICT (stat_date) DO NOTHING;

-- Comentários para documentação
COMMENT ON TABLE posts IS 'Armazena todos os posts coletados do TabNews';
COMMENT ON TABLE rankings IS 'Histórico de rankings calculados para os posts';
COMMENT ON TABLE daily_stats IS 'Estatísticas diárias agregadas do sistema';
COMMENT ON TABLE system_logs IS 'Logs do sistema para monitoramento e debug';
COMMENT ON TABLE crawler_executions IS 'Registro de execuções do crawler';
COMMENT ON TABLE health_checks IS 'Registro de verificações de saúde do sistema';

COMMENT ON FUNCTION calculate_post_score IS 'Calcula o score de um post baseado em tabcoins, comentários e idade';
COMMENT ON FUNCTION cleanup_old_logs IS 'Remove logs antigos para manter o banco otimizado';
COMMENT ON FUNCTION get_quick_stats IS 'Retorna estatísticas rápidas do sistema';

-- Conceder permissões ao usuário do crawler
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO crawler_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO crawler_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO crawler_user;

-- Configurações de performance
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
ALTER SYSTEM SET max_connections = 100;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Mensagem de sucesso
DO $$
BEGIN
    RAISE NOTICE 'Banco de dados inicializado com sucesso!';
    RAISE NOTICE 'Tabelas criadas: posts, rankings, daily_stats, system_logs, crawler_executions, health_checks';
    RAISE NOTICE 'Índices e funções criados para otimização';
END $$;