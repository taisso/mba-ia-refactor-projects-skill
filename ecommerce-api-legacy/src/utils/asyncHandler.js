// Encaminha rejeições de handlers async ao error handler central (Express 4).
module.exports = (handler) => (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);
