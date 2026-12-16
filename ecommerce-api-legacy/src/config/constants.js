const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Regra do gateway simulado: cartões que começam com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

const DEFAULT_PORT = 3000;

module.exports = { PAYMENT_STATUS, APPROVED_CARD_PREFIX, DEFAULT_PORT };
