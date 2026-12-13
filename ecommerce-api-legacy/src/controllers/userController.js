const userModel = require('../models/userModel');

// Matrículas e pagamentos do usuário são mantidos como histórico financeiro
// (a remoção em cascata é uma decisão de negócio pendente).
const DELETE_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

async function deleteUser({ db }, id) {
    await userModel.deleteById(db, id);
    return DELETE_MESSAGE;
}

module.exports = { deleteUser };
