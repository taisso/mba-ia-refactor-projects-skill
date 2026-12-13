const express = require('express');
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createAdminRoutes } = require('./routes/adminRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { createRequireAdmin } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');

// Monta a aplicação Express com as dependências recebidas (sem estado global).
function createApp({ db, config, logger, paymentService }) {
    const deps = { db, paymentService };
    const requireAdmin = createRequireAdmin(config);

    const app = express();
    app.use(express.json());
    app.use(createCheckoutRoutes(deps));
    app.use(createAdminRoutes(deps, requireAdmin));
    app.use(createUserRoutes(deps, requireAdmin));
    app.use(createErrorHandler(logger));
    return app;
}

module.exports = { createApp };
