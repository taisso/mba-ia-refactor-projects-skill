const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_LENGTH = 64;

async function hash(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const derived = await scrypt(password, salt, KEY_LENGTH);
    return `${salt}:${derived.toString('hex')}`;
}

async function verify(password, stored) {
    const [salt, hashHex] = String(stored).split(':');
    if (!salt || !hashHex) return false;
    const expected = Buffer.from(hashHex, 'hex');
    const candidate = await scrypt(password, salt, expected.length);
    return crypto.timingSafeEqual(candidate, expected);
}

function generateRandomPassword() {
    return crypto.randomBytes(18).toString('base64url');
}

module.exports = { hash, verify, generateRandomPassword };
