const LEVELS = { debug: 10, info: 20, warn: 30, error: 40, silent: 100 };

function createLogger(level = process.env.LOG_LEVEL || 'info') {
  const threshold = LEVELS[level] ?? LEVELS.info;
  const write = (name, stream) => (...args) => {
    if (LEVELS[name] >= threshold) stream(`[${new Date().toISOString()}] ${name.toUpperCase()}`, ...args);
  };
  return {
    debug: write('debug', console.log),
    info: write('info', console.log),
    warn: write('warn', console.warn),
    error: write('error', console.error),
  };
}

module.exports = { createLogger };
