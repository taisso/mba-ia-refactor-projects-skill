const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

// Rotas administrativas exigem o header X-Admin-Token igual a ADMIN_TOKEN.
// Sem ADMIN_TOKEN configurado, o acesso administrativo fica fechado.
function createRequireAdmin({ adminToken }) {
    const expected = Buffer.from(adminToken || '');
    return (req, res, next) => {
        const provided = Buffer.from(req.get('X-Admin-Token') || '');
        const ok = expected.length > 0
            && provided.length === expected.length
            && crypto.timingSafeEqual(provided, expected);
        next(ok ? undefined : new UnauthorizedError());
    };
}

module.exports = { createRequireAdmin };
