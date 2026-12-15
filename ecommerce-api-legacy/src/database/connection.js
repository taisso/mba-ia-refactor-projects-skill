const sqlite3 = require('sqlite3');

function openDatabase(path) {
    const raw = new sqlite3.Database(path);
    let txQueue = Promise.resolve();

    const db = {
        raw,
        run: (sql, params = []) => new Promise((resolve, reject) => {
            raw.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                resolve({ lastID: this.lastID, changes: this.changes });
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
        // Transações são serializadas: a conexão SQLite é única e não suporta BEGIN aninhado.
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

module.exports = { openDatabase };
