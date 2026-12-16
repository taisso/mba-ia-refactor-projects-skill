const { ValidationError } = require('../errors');

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_RE = /^\d{12,19}$/;

const isPositiveInt = (v) => Number.isInteger(v) && v > 0;

// Contrato externo: usr, eml, pwd, c_id, card.
function parseCheckoutInput(body) {
  const { usr, eml, pwd, c_id: rawCourseId, card } = body || {};
  if (!usr || !eml || !rawCourseId || !card) throw new ValidationError('Bad Request');
  if (typeof usr !== 'string' || typeof eml !== 'string' || !EMAIL_RE.test(eml)) {
    throw new ValidationError('Nome ou e-mail inválido');
  }
  const courseId = Number(rawCourseId);
  if (!isPositiveInt(courseId)) throw new ValidationError('c_id inválido');
  if (typeof card !== 'string' || !CARD_RE.test(card)) throw new ValidationError('Cartão inválido');
  if (pwd !== undefined && typeof pwd !== 'string') throw new ValidationError('Senha inválida');
  return { name: usr, email: eml, password: pwd, courseId, card };
}

function parseId(raw) {
  const id = Number(raw);
  if (!/^\d+$/.test(String(raw)) || !isPositiveInt(id)) throw new ValidationError('ID inválido');
  return id;
}

module.exports = { parseCheckoutInput, parseId };
