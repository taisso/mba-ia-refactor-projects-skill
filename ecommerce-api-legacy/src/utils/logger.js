const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (name, out) => (message, ...meta) => {
        if (LEVELS[name] < threshold) return;
        out(`${new Date().toISOString()} [${name.toUpperCase()}] ${message}`, ...meta);
    };
    return {
        debug: write('debug', console.log),
        info: write('info', console.log),
        warn: write('warn', console.warn),
        error: write('error', console.error),
    };
}

module.exports = { createLogger };
