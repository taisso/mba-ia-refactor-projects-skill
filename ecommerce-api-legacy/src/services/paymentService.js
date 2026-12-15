const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/constants');

const maskCard = (card) => `****${card.slice(-4)}`;

// Gateway simulado: a chave vem da config e nunca é logada.
function createPaymentService({ gatewayKey, logger }) {
    if (!gatewayKey) logger.warn('PAYMENT_GATEWAY_KEY não definida; usando gateway simulado.');

    return {
        charge(card, amount) {
            logger.info(`Processando pagamento de ${amount} no cartão ${maskCard(card)}`);
            return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentService };
