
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
