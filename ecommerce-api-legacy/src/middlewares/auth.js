const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

const digest = (value) => crypto.createHash('sha256').update(String(value)).digest();

// Admin = Authorization: Bearer <ADMIN_TOKEN>, comparado em tempo constante.
function createAuth({ config }) {
  const expected = digest(config.adminToken);
  const requireAdmin = (req, res, next) => {
    const [scheme, token] = (req.get('Authorization') || '').split(' ');
    if (scheme !== 'Bearer' || !token || !crypto.timingSafeEqual(digest(token), expected)) {
      return next(new UnauthorizedError());
    }
    req.identity = { role: 'admin' };
    return next();
  };
  return { requireAdmin };
}

module.exports = { createAuth };
