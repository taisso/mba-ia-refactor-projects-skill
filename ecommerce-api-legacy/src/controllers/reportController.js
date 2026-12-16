const reportModel = require('../models/reportModel');
const { PAYMENT_STATUS } = require('../config/constants');

function buildFinancialReport(rows) {
  const byCourse = new Map();
  for (const row of rows) {
    if (!byCourse.has(row.course_id)) {
      byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
    }
    if (row.enrollment_id === null) continue;
    const entry = byCourse.get(row.course_id);
    if (row.status === PAYMENT_STATUS.PAID) entry.revenue += row.amount;
    entry.students.push({ student: row.student_name ?? 'Unknown', paid: row.amount ?? 0 });
  }
  return [...byCourse.values()];
}

async function financialReport({ db }) {
  return buildFinancialReport(await reportModel.financialRows(db));
}

module.exports = { financialReport, buildFinancialReport };
