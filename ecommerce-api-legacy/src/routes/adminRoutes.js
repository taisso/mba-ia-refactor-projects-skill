const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const reportController = require('../controllers/reportController');

module.exports = (deps, { requireAdmin }) => {
  const router = express.Router();
  router.get('/api/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
    res.json(await reportController.financialReport(deps));
  }));
  return router;
};
