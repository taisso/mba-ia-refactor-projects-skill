const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const userController = require('../controllers/userController');
const { parseId } = require('../controllers/validators');

module.exports = (deps, { requireAdmin }) => {
  const router = express.Router();
  router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
    res.send(await userController.deleteUser(deps, parseId(req.params.id)));
  }));
  return router;
};
