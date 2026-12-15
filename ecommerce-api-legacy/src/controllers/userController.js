const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const { ValidationError, NotFoundError } = require('../errors');

async function deleteUser({ db }, rawId) {
    const id = Number(rawId);
    if (!Number.isInteger(id) || id <= 0) throw new ValidationError('Bad Request');

    await db.transaction(async () => {
        const user = await userModel.findById(db, id);
        if (!user) throw new NotFoundError('Usuário não encontrado');
        await paymentModel.deleteByUserId(db, id);
        await enrollmentModel.deleteByUserId(db, id);
        await userModel.deleteById(db, id);
    });

    return 'Usuário deletado, junto com suas matrículas e pagamentos.';
}

module.exports = { deleteUser };
