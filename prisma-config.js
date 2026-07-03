// Configuração do Prisma para o TabNews Crawler
const { PrismaClient } = require('@prisma/client');
const path = require('path');

// Configurar o caminho para o schema.prisma do projeto principal
const schemaPath = path.join(__dirname, '..', '..', '..', 'prisma', 'schema.prisma');

// Criar instância do Prisma Client
const prisma = new PrismaClient({
  datasources: {
    db: {
      url: process.env.DATABASE_URL
    }
  }
});

// Função para conectar ao banco
async function connectDatabase() {
  try {
    await prisma.$connect();
    console.log('✅ Conectado ao banco de dados PostgreSQL via Prisma');
    return prisma;
  } catch (error) {
    console.error('❌ Erro ao conectar ao banco de dados:', error);
    throw error;
  }
}

// Função para desconectar do banco
async function disconnectDatabase() {
  try {
    await prisma.$disconnect();
    console.log('✅ Desconectado do banco de dados');
  } catch (error) {
    console.error('❌ Erro ao desconectar do banco de dados:', error);
  }
}

// Exportar instância e funções
module.exports = {
  prisma,
  connectDatabase,
  disconnectDatabase
};