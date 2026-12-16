const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const { NotFoundError } = require('../errors');

// Remove o usuário e os dados que o referenciam (neto → filho → pai) numa única transação.
async function deleteUser({ db, logger }, id) {
  await db.transaction(async () => {
    if (!(await userModel.findById(db, id))) throw new NotFoundError('Usuário não encontrado');
    await paymentModel.deleteByUserId(db, id);
    await enrollmentModel.deleteByUserId(db, id);
    await userModel.deleteById(db, id);
  });
  logger.info(`Usuário ${id} removido com matrículas e pagamentos`);
  return 'Usuário e dados associados (matrículas e pagamentos) deletados.';
}

module.exports = { deleteUser };
