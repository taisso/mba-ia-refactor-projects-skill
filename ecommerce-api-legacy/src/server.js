const express = require('express');
const { createAuth } = require('./middlewares/auth');
const { createErrorHandler } = require('./middlewares/errorHandler');
const checkoutRoutes = require('./routes/checkoutRoutes');
const adminRoutes = require('./routes/adminRoutes');
const userRoutes = require('./routes/userRoutes');

// Composition root: recebe as dependências prontas (banco, config, serviços).
function createApp(deps) {
  const app = express();
  app.use(express.json());

  const auth = createAuth(deps);
  app.use(checkoutRoutes(deps));
  app.use(adminRoutes(deps, auth));
  app.use(userRoutes(deps, auth));

  app.use(createErrorHandler(deps));
  return app;
}

module.exports = { createApp };
