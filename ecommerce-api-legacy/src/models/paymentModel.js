const create = (db, enrollmentId, amount, status) =>
    db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]);

const deleteByUserId = (db, userId) => db.run(
    'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
    [userId],
);

module.exports = { create, deleteByUserId };
