const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const userController = require('../controllers/userController');

function createUserRoutes(deps, requireAdmin) {
    const router = express.Router();

    router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
        res.send(await userController.deleteUser(deps, req.params.id));
    }));

    return router;
}

module.exports = { createUserRoutes };
