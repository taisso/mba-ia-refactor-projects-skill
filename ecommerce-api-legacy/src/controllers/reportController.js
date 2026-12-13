const reportModel = require('../models/reportModel');
const { PAYMENT_STATUS } = require('../config/constants');

async function financialReport({ db }) {
    const rows = await reportModel.financialRows(db);
    const byCourse = new Map();

    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        const courseData = byCourse.get(row.course_id);
        if (row.enrollment_id === null) continue;

        if (row.payment_status === PAYMENT_STATUS.PAID) {
            courseData.revenue += row.payment_amount;
        }
        courseData.students.push({
            student: row.user_id !== null ? row.student_name : 'Unknown',
            paid: row.payment_amount !== null ? row.payment_amount : 0,
        });
    }

    return [...byCourse.values()];
}

module.exports = { financialReport };
