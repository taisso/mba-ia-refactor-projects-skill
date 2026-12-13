const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

// Exige o header X-Admin-Token igual a ADMIN_TOKEN. Sem ADMIN_TOKEN configurado, nega tudo.
function createRequireAdmin(config) {
    const expected = Buffer.from(config.adminToken || '');
    return (req, res, next) => {
        const provided = Buffer.from(req.get('X-Admin-Token') || '');
        const valid = expected.length > 0
            && provided.length === expected.length
            && crypto.timingSafeEqual(provided, expected);
        next(valid ? undefined : new UnauthorizedError());
    };
}

module.exports = { createRequireAdmin };
