const sqlite3 = require('sqlite3');

// Wrapper com Promises sobre o sqlite3 e transações serializadas
// (uma única conexão: duas transações concorrentes não podem se intercalar).
function open(path) {
  const raw = new sqlite3.Database(path);
  let txQueue = Promise.resolve();

  const db = {
    raw,
    run: (sql, params = []) => new Promise((resolve, reject) => {
      raw.run(sql, params, function onRun(err) {
        if (err) reject(err);
        else resolve({ lastID: this.lastID, changes: this.changes });
      });
    }),
    get: (sql, params = []) => new Promise((resolve, reject) => {
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    }),
    all: (sql, params = []) => new Promise((resolve, reject) => {
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    }),
    exec: (sql) => new Promise((resolve, reject) => {
      raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    }),
    transaction(work) {
      const result = txQueue.then(async () => {
        await db.run('BEGIN');
        try {
          const value = await work();
          await db.run('COMMIT');
          return value;
        } catch (err) {
          await db.run('ROLLBACK');
          throw err;
        }
      });
      txQueue = result.catch(() => {});
      return result;
    },
    close: () => new Promise((resolve, reject) => raw.close((err) => (err ? reject(err) : resolve()))),
  };
  return db;
}

module.exports = { open };
