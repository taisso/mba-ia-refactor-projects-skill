const crypto = require('crypto');
const { DEFAULT_PORT } = require('./constants');

// Segredo ausente vira valor aleatório efêmero, com aviso; nunca um default fixo no código.
function secretFromEnv(name, warnings) {
  const value = process.env[name];
  if (value) return value;
  warnings.push(`${name} não definida; usando valor aleatório temporário.`);
  return crypto.randomBytes(24).toString('hex');
}

function loadConfig() {
  const warnings = [];
  const config = Object.freeze({
    port: Number(process.env.PORT) || DEFAULT_PORT,
    dbPath: process.env.DB_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    adminToken: secretFromEnv('ADMIN_TOKEN', warnings),
    seedUserPassword: secretFromEnv('SEED_USER_PASSWORD', warnings),
  });
  return { config, warnings };
}

module.exports = { loadConfig };
