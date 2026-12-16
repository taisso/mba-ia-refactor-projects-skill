const userModel = require('../models/userModel');
const courseModel = require('../models/courseModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { PAYMENT_STATUS } = require('../config/constants');
const { NotFoundError, UnauthorizedError, ValidationError, PaymentDeniedError } = require('../errors');

async function resolveBuyer({ db, passwordService }, { name, email, password }) {
  const existing = await userModel.findByEmail(db, email);
  if (existing) {
    // Conta existente: só compra em nome dela quem sabe a senha.
    const ok = password && await passwordService.verifyPassword(password, existing.pass);
    if (!ok) throw new UnauthorizedError('Credenciais inválidas');
    return { userId: existing.id };
  }
  if (!password) throw new ValidationError('Senha obrigatória para criar a conta');
  return { newUser: { name, email, passwordHash: await passwordService.hashPassword(password) } };
}

async function checkout(deps, input) {
  const { db, paymentService, logger } = deps;

  const course = await courseModel.findActiveById(db, input.courseId);
  if (!course) throw new NotFoundError('Curso não encontrado');

  const buyer = await resolveBuyer(deps, input);

  // Pagamento decidido antes de qualquer escrita: recusa não deixa conta nem matrícula.
  const status = paymentService.charge({ card: input.card, amount: course.price });
  if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError();

  const { userId, enrollmentId } = await db.transaction(async () => {
    const uid = buyer.userId ?? (await userModel.create(db, buyer.newUser)).lastID;
    const { lastID: enrId } = await enrollmentModel.create(db, uid, course.id);
    await paymentModel.create(db, enrId, course.price, status);
    await auditLogModel.create(db, `Checkout curso ${course.id} por ${uid}`);
    return { userId: uid, enrollmentId: enrId };
  });

  logger.info(`Checkout concluído: curso ${course.id}, usuário ${userId}, matrícula ${enrollmentId}`);
  return { msg: 'Sucesso', enrollment_id: enrollmentId };
}

module.exports = { checkout };
