const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const checkoutController = require('../controllers/checkoutController');

function createCheckoutRoutes(deps) {
    const router = express.Router();

    router.post('/api/checkout', asyncHandler(async (req, res) => {
        const { usr, eml, pwd, c_id: courseId, card } = req.body || {};
        const result = await checkoutController.checkout(deps, { name: usr, email: eml, password: pwd, courseId, card });
        res.status(200).json(result);
    }));

    return router;
}

module.exports = { createCheckoutRoutes };
