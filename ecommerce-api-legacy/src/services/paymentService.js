const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/constants');

function createPaymentService({ config, logger }) {
    if (!config.paymentGatewayKey) {
        logger.warn('PAYMENT_GATEWAY_KEY não definida; gateway de pagamento em modo simulado.');
    }

    return {
        // Gateway simulado: aprova cartões com o prefixo configurado.
        charge(card, amount) {
            logger.info(`Processando pagamento do cartão final ${card.slice(-4)}`, { amount });
            return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentService };
