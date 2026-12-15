const { COURSE_ACTIVE } = require('../config/constants');

const findActiveById = (db, id) =>
    db.get('SELECT id, title, price, active FROM courses WHERE id = ? AND active = ?', [id, COURSE_ACTIVE]);

module.exports = { findActiveById };
