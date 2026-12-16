const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const checkoutController = require('../controllers/checkoutController');
const { parseCheckoutInput } = require('../controllers/validators');

module.exports = (deps) => {
  const router = express.Router();
  router.post('/api/checkout', asyncHandler(async (req, res) => {
    const result = await checkoutController.checkout(deps, parseCheckoutInput(req.body));
    res.status(200).json(result);
  }));
  return router;
};
