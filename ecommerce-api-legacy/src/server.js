const config = require('./config');
const { createApp } = require('./app');
const { openDatabase } = require('./database/connection');
const { initSchema, seed } = require('./database/schema');
const passwordService = require('./services/passwordService');
const { createPaymentService } = require('./services/paymentService');
const { createLogger } = require('./utils/logger');

async function start() {
    const logger = createLogger(config.logLevel);
    const db = openDatabase(config.dbPath);
    await initSchema(db);
    await seed(db, passwordService);

    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido; rotas administrativas ficarão fechadas (401).');

    const paymentService = createPaymentService({ gatewayKey: config.paymentGatewayKey, logger });
    const app = createApp({ db, config, logger, paymentService, passwordService });

    app.listen(config.port, () => logger.info(`LMS API rodando na porta ${config.port}`));
}

start().catch((err) => {
    console.error('Falha ao iniciar a aplicação', err);
    process.exit(1);
});
