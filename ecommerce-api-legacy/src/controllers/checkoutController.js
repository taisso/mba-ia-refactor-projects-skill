const courseModel = require('../models/courseModel');
const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { hashPassword } = require('../services/passwordService');
const { PAYMENT_STATUS } = require('../config/constants');
const { ValidationError, NotFoundError, PaymentDeniedError } = require('../errors');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

// Contrato externo: { usr, eml, pwd, c_id, card }.
function parseCheckoutInput(body = {}) {
    const { usr: name, eml: email, pwd: password, c_id: rawCourseId, card } = body;

    if (!name || !email || !rawCourseId || !card) throw new ValidationError();
    if (!isNonEmptyString(name) || !isNonEmptyString(email) || !isNonEmptyString(card)) throw new ValidationError();
    if (password !== undefined && password !== null && typeof password !== 'string') throw new ValidationError();

    const courseId = Number(rawCourseId);
    if (!Number.isInteger(courseId) || courseId <= 0) throw new NotFoundError('Curso não encontrado');

    return { name, email, password: password || null, courseId, card };
}

async function checkout({ db, paymentService }, body) {
    const input = parseCheckoutInput(body);

    const course = await courseModel.findActiveById(db, input.courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const existingUser = await userModel.findIdByEmail(db, input.email);

    const status = paymentService.charge(input.card, course.price);
    if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError();

    // Sem senha informada o usuário fica sem credencial (nada de senha padrão conhecida).
    const passwordHash = !existingUser && input.password ? await hashPassword(input.password) : null;

    const enrollmentId = await db.transaction(async () => {
        const userId = existingUser
            ? existingUser.id
            : await userModel.create(db, { name: input.name, email: input.email, passwordHash });
        const newEnrollmentId = await enrollmentModel.create(db, userId, course.id);
        await paymentModel.create(db, newEnrollmentId, course.price, status);
        await auditLogModel.log(db, `Checkout curso ${course.id} por ${userId}`);
        return newEnrollmentId;
    });

    return { msg: 'Sucesso', enrollment_id: enrollmentId };
}

module.exports = { checkout };
