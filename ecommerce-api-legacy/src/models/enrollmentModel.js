const create = (db, userId, courseId) =>
    db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);

const deleteByUserId = (db, userId) => db.run('DELETE FROM enrollments WHERE user_id = ?', [userId]);

module.exports = { create, deleteByUserId };
