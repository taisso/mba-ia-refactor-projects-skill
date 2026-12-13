const findIdByEmail = (db, email) =>
    db.get('SELECT id FROM users WHERE email = ?', [email]);

const create = async (db, { name, email, passwordHash }) => {
    const { lastID } = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, passwordHash]);
    return lastID;
};

const deleteById = (db, id) => db.run('DELETE FROM users WHERE id = ?', [id]);

module.exports = { findIdByEmail, create, deleteById };
