const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/constants');

// Gateway simulado. A chave fica só aqui e nunca é registrada em log.
function createPaymentService({ gatewayKey, logger }) {
  return {
    charge({ card, amount }) {
      logger.info(`Processando pagamento de ${amount} no cartão final ${card.slice(-4)}`);
      void gatewayKey; // seria usada na chamada ao gateway real
      return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    },
  };
}

module.exports = { createPaymentService };
