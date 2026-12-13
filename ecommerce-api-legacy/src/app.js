// Entry point (npm start): composition root.
const config = require('./config');
const { createLogger } = require('./utils/logger');
const { openDatabase } = require('./database/connection');
const { initDatabase } = require('./database/schema');
const { createPaymentService } = require('./services/paymentService');
const { createApp } = require('./server');

async function main() {
    const logger = createLogger(config.logLevel);
    if (!config.adminToken) {
        logger.warn('ADMIN_TOKEN não definido; rotas administrativas responderão 401.');
    }

    const db = openDatabase(config.dbPath);
    await initDatabase(db);

    const paymentService = createPaymentService({ config, logger });
    const app = createApp({ db, config, logger, paymentService });

    app.listen(config.port, () => {
        logger.info(`LMS API rodando na porta ${config.port}`);
    });
}

main().catch((err) => {
    console.error('Falha ao iniciar a aplicação:', err);
    process.exit(1);
});
