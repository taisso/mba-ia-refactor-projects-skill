const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Regra simulada do gateway: cartões iniciados por este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

const SCRYPT_KEY_LENGTH = 64;
const SALT_BYTES = 16;

module.exports = { PAYMENT_STATUS, APPROVED_CARD_PREFIX, SCRYPT_KEY_LENGTH, SALT_BYTES };
