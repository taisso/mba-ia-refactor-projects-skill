const { AppError } = require('../errors');

// Mantém o formato original da API: erros em texto puro.
function createErrorHandler(logger) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err instanceof AppError) {
            return res.status(err.statusCode).send(err.message);
        }
        if (err.type === 'entity.parse.failed' || (err.status >= 400 && err.status < 500)) {
            return res.status(err.status || 400).send('Bad Request');
        }
        logger.error(`Erro não tratado em ${req.method} ${req.originalUrl}: ${err.message}`);
        return res.status(500).send('Erro interno');
    };
}

module.exports = { createErrorHandler };
