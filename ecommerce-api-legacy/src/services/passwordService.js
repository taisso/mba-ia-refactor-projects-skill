const crypto = require('crypto');
const { promisify } = require('util');
const { SCRYPT_KEY_LENGTH, SALT_BYTES } = require('../config/constants');

const scrypt = promisify(crypto.scrypt);

async function hashPassword(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const derived = await scrypt(password, salt, SCRYPT_KEY_LENGTH);
    return `${salt}:${derived.toString('hex')}`;
}

module.exports = { hashPassword };
