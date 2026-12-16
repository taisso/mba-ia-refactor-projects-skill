const { loadConfig } = require('./config');
const { open } = require('./database/connection');
const { initSchema, seed } = require('./database/schema');
const passwordService = require('./services/passwordService');
const { createPaymentService } = require('./services/paymentService');
const { createLogger } = require('./utils/logger');
const { createApp } = require('./server');

async function buildDeps({ config, logger }) {
  const db = open(config.dbPath);
  await initSchema(db);
  await seed(db, { passwordService, seedUserPassword: config.seedUserPassword });
  const paymentService = createPaymentService({ gatewayKey: config.paymentGatewayKey, logger });
  return { db, config, logger, passwordService, paymentService };
}

async function main() {
  const { config, warnings } = loadConfig();
  const logger = createLogger();
  warnings.forEach((w) => logger.warn(w));
  const deps = await buildDeps({ config, logger });
  createApp(deps).listen(config.port, () => {
    logger.info(`LMS API rodando na porta ${config.port}`);
  });
}

if (require.main === module) {
  main().catch((err) => {
    console.error('Falha ao iniciar a aplicação:', err);
    process.exit(1);
  });
}

module.exports = { buildDeps };
