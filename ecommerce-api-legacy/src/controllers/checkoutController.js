const courseModel = require('../models/courseModel');
const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { PAYMENT_STATUS } = require('../config/constants');
const { ValidationError, NotFoundError, PaymentDeclinedError } = require('../errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{4,19}$/;

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

function validateCheckout({ name, email, password, courseId, card }) {
    const id = Number(courseId);
    const valid = isNonEmptyString(name)
        && isNonEmptyString(email) && EMAIL_PATTERN.test(email)
        && (password === undefined || password === null || typeof password === 'string')
        && Number.isInteger(id) && id > 0
        && typeof card === 'string' && CARD_PATTERN.test(card);
    if (!valid) throw new ValidationError('Bad Request');
    return { name: name.trim(), email: email.trim(), password: password || null, courseId: id, card };
}

async function findOrCreateUser({ db, passwordService }, { name, email, password }) {
    const existing = await userModel.findByEmail(db, email);
    if (existing) return existing.id;
    // Sem senha informada, gera uma aleatória em vez de um default conhecido.
    const passwordHash = await passwordService.hash(password || passwordService.generateRandomPassword());
    const { lastID } = await userModel.create(db, { name, email, passwordHash });
    return lastID;
}

async function checkout({ db, paymentService, passwordService, logger }, input) {
    const { name, email, password, courseId, card } = validateCheckout(input);

    const course = await courseModel.findActiveById(db, courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const status = paymentService.charge(card, course.price);
    if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeclinedError();

    const enrollmentId = await db.transaction(async () => {
        const userId = await findOrCreateUser({ db, passwordService }, { name, email, password });
        const { lastID } = await enrollmentModel.create(db, userId, course.id);
        await paymentModel.create(db, lastID, course.price, status);
        await auditLogModel.log(db, `Checkout curso ${course.id} por ${userId}`);
        return lastID;
    });

    logger.info(`Checkout concluído: matrícula ${enrollmentId} no curso "${course.title}"`);
    return { msg: 'Sucesso', enrollment_id: enrollmentId };
}

module.exports = { checkout };
