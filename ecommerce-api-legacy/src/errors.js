class AppError extends Error {
  constructor(message, statusCode = 400) {
    super(message);
    this.name = this.constructor.name;
    this.statusCode = statusCode;
  }
}

class ValidationError extends AppError { constructor(m = 'Bad Request') { super(m, 400); } }
class UnauthorizedError extends AppError { constructor(m = 'Unauthorized') { super(m, 401); } }
class NotFoundError extends AppError { constructor(m = 'Not Found') { super(m, 404); } }
class PaymentDeniedError extends AppError { constructor(m = 'Pagamento recusado') { super(m, 400); } }

module.exports = { AppError, ValidationError, UnauthorizedError, NotFoundError, PaymentDeniedError };
