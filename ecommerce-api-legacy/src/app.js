const express = require('express');
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createAdminRoutes } = require('./routes/adminRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { createRequireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');

// Composition root: recebe as dependências prontas e monta a aplicação.
function createApp({ db, config, logger, paymentService, passwordService }) {
    const deps = { db, logger, paymentService, passwordService };
    const requireAdmin = createRequireAdmin(config);

    const app = express();
    app.use(express.json());
    app.use(createCheckoutRoutes(deps));
    app.use(createAdminRoutes(deps, requireAdmin));
    app.use(createUserRoutes(deps, requireAdmin));
    app.use(createErrorHandler(deps));
    return app;
}

module.exports = { createApp };

// Compatibilidade: `node src/app.js` continua subindo o servidor.
if (require.main === module) require('./server');
