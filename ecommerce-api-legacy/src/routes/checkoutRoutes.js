const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const checkoutController = require('../controllers/checkoutController');

function createCheckoutRoutes(deps) {
    const router = express.Router();
    router.post('/api/checkout', asyncHandler(async (req, res) => {
        res.status(200).json(await checkoutController.checkout(deps, req.body));
    }));
    return router;
}

module.exports = { createCheckoutRoutes };
