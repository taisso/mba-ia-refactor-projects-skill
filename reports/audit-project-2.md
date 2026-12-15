================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Domain:  LMS com checkout de cursos (usuários, cursos, matrículas, pagamentos, audit logs)
Database: SQLite em memória (`:memory:`) via sqlite3 cru (API de callbacks)
Files:   3 analyzed | ~180 lines of code
Architecture: Monolito sem camadas — `src/AppManager.js` cria conexão, schema, seed e registra todas as rotas com SQL e regras inline
Date:    2026-12-15

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 4 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 3 | F-06, F-07, F-08 |
| MEDIUM | 4 | F-09, F-10, F-11, F-12 |
| LOW | 3 | F-13, F-14, F-15 |

## Findings

### F-01 [CRITICAL] Credenciais e chave de gateway de pagamento hardcoded
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded
- **File:** src/utils.js:2-5
- **Description:** O objeto `config` contém segredos literais versionados: `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave de produção) e `smtpUser: "no-reply@fullcycle.com.br"`.
- **Impact:** Qualquer pessoa com acesso ao repositório obtém credenciais de produção do banco e do gateway de pagamento; rotação exige deploy de código.
- **Recommendation:** Mover toda configuração para `src/config/index.js` lendo de `process.env` (com `.env.example` documentando as variáveis), sem defaults secretos; remover os campos não usados (`dbUser`, `dbPass`, `smtpUser`) (Playbook P-02).

### F-02 [CRITICAL] God Class `AppManager` concentra banco, seed, rotas e regras de negócio
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** src/AppManager.js:1-141
- **Description:** Uma única classe acumula: conexão (`new sqlite3.Database(':memory:')`, linha 7), schema (12-16), seed (18-21), registro das rotas dos três domínios (28, 80, 131), validação de request (35), regra de pagamento (46), hashing de senha (68), queries SQL inline, agregação de relatório (89-123) e serialização das respostas.
- **Impact:** Impossível testar qualquer regra isoladamente; qualquer mudança em um domínio (checkout, relatório, usuários) toca o mesmo arquivo; alto acoplamento entre HTTP, persistência e negócio.
- **Recommendation:** Dividir em `config/`, `database/` (connection + schema/seed), `models/` (users, courses, enrollments, payments, auditLogs), `controllers/` (checkout, report, user), `services/` (payment, password), `routes/` e `middlewares/`, deixando `app.js` apenas como composition root (Playbook P-03).

### F-03 [CRITICAL] Hash de senha caseiro (base64 truncado) e senhas fracas/plaintext
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** src/utils.js:17-23; src/AppManager.js:18,68
- **Description:** `badCrypto` repete `Buffer.from(pwd).toString('base64').substring(0, 2)` 10000 vezes e devolve 10 caracteres — é apenas o prefixo base64 da senha repetido, reversível e sem salt. No checkout, ausência de senha vira `badCrypto(p || "123456")` (linha 68). O seed grava senha em texto puro: `VALUES ('Leonan', 'leonan@fullcycle.com.br', '123')` (linha 18).
- **Impact:** Senhas recuperáveis trivialmente em caso de vazamento; senhas distintas com mesmo prefixo colidem; contas criadas sem senha recebem uma senha padrão conhecida.
- **Recommendation:** Substituir por `crypto.scrypt` com salt aleatório (formato `salt:hash`) em `services/passwordService.js`; não aplicar senha default (gerar senha aleatória quando ausente) e gravar o seed já com hash (Playbook P-04).

### F-04 [CRITICAL] Número do cartão e chave do gateway escritos no log
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** src/AppManager.js:45
- **Description:** `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` registra o PAN completo do cartão e a chave secreta do gateway a cada checkout.
- **Impact:** Vazamento de dados de cartão (violação PCI-DSS) e da chave de pagamento para qualquer sistema/pessoa com acesso aos logs.
- **Recommendation:** Remover o log; se necessário, logar apenas os 4 últimos dígitos mascarados e nunca a chave (Playbook P-05).

### F-05 [CRITICAL] Relatório financeiro e exclusão de usuário sem autenticação
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** src/AppManager.js:80,131
- **Description:** `app.get('/api/admin/financial-report', ...)` expõe receita e nomes de alunos, e `app.delete('/api/users/:id', ...)` apaga usuários — ambos sem qualquer verificação de identidade ou perfil.
- **Impact:** Qualquer cliente anônimo lê dados financeiros/pessoais e apaga contas arbitrárias.
- **Recommendation:** Criar `middlewares/auth.js` (token administrativo via `ADMIN_TOKEN` do ambiente, comparação em tempo constante) e aplicá-lo às duas rotas: (a) `GET /api/admin/financial-report`; (b) `DELETE /api/users/:id` (Playbook P-06).

### F-06 [HIGH] Checkout e exclusão sem transação; callback hell com contadores manuais
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação / callback hell
- **File:** src/AppManager.js:37-76,50-62,86-99,117-122,131-136
- **Description:** (a) O checkout faz `INSERT INTO users` (69), `INSERT INTO enrollments` (50), `INSERT INTO payments` (54) e `INSERT INTO audit_logs` (57) em callbacks aninhados 5+ níveis, sem `BEGIN/COMMIT/ROLLBACK` — falha no pagamento deixa matrícula sem pagamento. (b) `DELETE FROM users WHERE id = ?` (133) não remove `enrollments.user_id` nem `payments.enrollment_id` dependentes (schema 14-15) e a própria resposta admite: `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."` (135). (c) O relatório controla o fim das consultas com contadores manuais `coursesPending`/`enrPending` (86-99, 117-122).
- **Impact:** Dados inconsistentes (matrículas sem pagamento, registros órfãos), relatório financeiro contando matrículas de usuários inexistentes; fluxo frágil e difícil de manter.
- **Recommendation:** Migrar para `async/await` com helpers promisificados e: (a) executar criação de usuário + matrícula + pagamento + audit log do checkout em uma única transação com rollback; (b) excluir pagamentos, matrículas e o usuário na mesma transação, retornando 404 se o usuário não existe e uma mensagem honesta de sucesso; (c) substituir os contadores manuais por consultas `await` sequenciais/agregadas (Playbook P-10).

### F-07 [HIGH] Regras de negócio dentro dos handlers de rota
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** src/AppManager.js:28-78,80-128
- **Description:** O handler de checkout (51 linhas) decide aprovação de pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`, 46), cria usuário com hash de senha (66-72), grava matrícula/pagamento/auditoria e serializa a resposta. O handler de relatório (49 linhas) calcula receita (`courseData.revenue += payment.amount`, 108-110) dentro dos callbacks de query.
- **Impact:** Regras de pagamento e de receita não reutilizáveis nem testáveis sem subir HTTP + banco; integração de pagamento acoplada à rota.
- **Recommendation:** (a) Mover o fluxo de checkout para `controllers/checkoutController.js` e a aprovação de pagamento para `services/paymentService.js`; (b) mover a montagem do relatório para `controllers/reportController.js`, deixando as rotas só com binding HTTP (Playbook P-09).

### F-08 [HIGH] Estado global mutável exportado e dependências instanciadas internamente
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** src/utils.js:9-15,25; src/AppManager.js:2,7,59; src/app.js:8
- **Description:** `let globalCache = {}` e `let totalRevenue = 0` são exportados como estado de módulo (`module.exports = { ..., globalCache, totalRevenue }`); `logAndCache` muta o cache global a cada checkout (59) e ele nunca é lido. A conexão é criada dentro do construtor (`this.db = new sqlite3.Database(':memory:')`, 7), sem possibilidade de injeção.
- **Impact:** Vazamento de memória crescente (uma chave por usuário), estado compartilhado imprevisível, impossível substituir banco/serviços em testes.
- **Recommendation:** Remover `globalCache`, `totalRevenue` e `logAndCache`; criar a conexão em `database/connection.js` e injetá-la nos models/controllers via composition root `createApp(deps)` (Playbook P-11).

### F-09 [MEDIUM] Query N+1 no relatório financeiro
- **Anti-pattern:** AP-11 Query N+1
- **File:** src/AppManager.js:89-92,102-106
- **Description:** Para cada curso (`courses.forEach`, 89) executa `SELECT * FROM enrollments WHERE course_id = ?` (92); para cada matrícula (`enrollments.forEach`, 102) executa `SELECT name, email FROM users ...` (104) e `SELECT amount, status FROM payments ...` (106): 1 + C + 2·E queries.
- **Impact:** Tempo de resposta cresce linearmente com matrículas; sobrecarga no banco.
- **Recommendation:** Uma única query com `LEFT JOIN` courses → enrollments → users → payments, agregando em memória no controller (Playbook P-07).

### F-10 [MEDIUM] Erros ignorados, respostas em texto solto e ausência de handler central
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** src/AppManager.js:35,38,41,48,51,55,57,70,84,92,104,106,133
- **Description:** Erros respondidos como strings soltas com formatos diferentes (`res.status(400).send("Bad Request")`, `send("Erro DB")`, `send("Erro Matrícula")`...). Vários callbacks ignoram `err` (57, 92, 104, 106, 133) — em 92 um erro torna `enrollments` indefinido e `enrollments.length` lança exceção dentro do callback, derrubando o processo; em 133 o DELETE responde sucesso mesmo falhando. Não existe middleware `(err, req, res, next)`. O 404 de curso também mascara erros de banco (`if (err || !course)`, 38).
- **Impact:** Clientes não conseguem tratar erros de forma consistente; falhas silenciosas e crash do servidor.
- **Recommendation:** Criar classes de erro (`AppError`/`NotFoundError`/`ValidationError`) e `middlewares/errorHandler.js` com corpo JSON padronizado `{ error: <mensagem> }`, propagando erros via `async` + `next(err)` (Playbook P-08).

### F-11 [MEDIUM] Validação de entrada insuficiente no checkout e na exclusão
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** src/AppManager.js:35,46,132
- **Description:** O checkout só testa truthiness (`if (!u || !e || !cid || !cc)`); `card` numérico (`"card": 4111...`) faz `cc.startsWith` (46) lançar `TypeError` dentro de callback do sqlite e derrubar o processo; e-mail não é validado. `req.params.id` (132) é usado sem checar se é inteiro.
- **Impact:** Um único request malformado derruba a API (DoS); dados inválidos persistidos.
- **Recommendation:** Validar tipos/formatos (strings não vazias, e-mail, `c_id` inteiro positivo, `card` string numérica, `id` inteiro) em um módulo de validação usado pelos controllers, respondendo 400 (Playbook P-15).

### F-12 [MEDIUM] APIs de callback e padrões obsoletos do Node
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** src/AppManager.js:26,37,40,50,54,57,69,83,92,104,106,133
- **Description:** Toda a persistência usa a API de callbacks do `sqlite3` (`this.db.get(..., (err, row) => ...)`), com `const self = this` (26) e `function(err)` (50, 54, 69) só para acessar `this.lastID`.
- **Impact:** Impede `async/await`, transações legíveis e propagação de erros para o handler central; origem direta do callback hell de F-06.
- **Recommendation:** Envolver `run/get/all` em Promises (`util.promisify` / wrapper retornando `{ lastID, changes }`) e usar arrow functions/`async` (Playbook P-12).

### F-13 [LOW] Magic numbers e strings de status soltas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** src/utils.js:6,19; src/AppManager.js:21,37,46,48,68,108
- **Description:** Porta `3000` fixa (utils 6), `10000` iterações (utils 19), prefixo `"4"` de aprovação de cartão (46), status `'PAID'`/`"DENIED"` repetidos (21, 46, 48, 108), `active = 1` (37), senha default `"123456"` (68).
- **Impact:** Regras escondidas em literais, divergência fácil entre locais.
- **Recommendation:** Centralizar em `config/constants.js` (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) e porta via `PORT` (Playbook P-13).

### F-14 [LOW] `console.log` usado como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** src/app.js:13; src/utils.js:13; src/AppManager.js:45
- **Description:** `console.log(\`Frankenstein LMS rodando...\`)`, `console.log(\`[LOG] Salvando no cache: ${key}\`)` e o log de cartão (F-04).
- **Impact:** Sem níveis, sem controle de saída nem estrutura.
- **Recommendation:** Logger mínimo em `utils/logger.js` com níveis (`info/warn/error`) sobre `console` (Playbook P-14).

### F-15 [LOW] Nomes crípticos, imports e configurações mortas
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** src/AppManager.js:2,29-33,104; src/utils.js:2-5,9-10
- **Description:** Variáveis `u`, `e`, `p`, `cid`, `cc` (29-33); `totalRevenue` importado e nunca usado (AppManager 2); `dbUser`, `dbPass`, `smtpUser` nunca lidos; `globalCache` nunca lido; `SELECT name, email` (104) busca `email` sem uso.
- **Impact:** Leitura difícil e código morto que confunde manutenção.
- **Recommendation:** Renomear internamente (`name`, `email`, `password`, `courseId`, `cardNumber`), mantendo os campos da API (`usr`, `eml`, `pwd`, `c_id`, `card`) por contrato; remover imports e configs mortos (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| src/AppManager.js:37,40,50,54,57,69,83,92,104,106,133 | API de callbacks do `sqlite3` (`db.get/all/run(sql, params, cb)`) | Wrapper com Promises + `async`/`await` |
| src/AppManager.js:26 | `const self = this` | Arrow functions / variáveis locais |
| src/AppManager.js:50,54,69 | `function(err) { this.lastID }` | Helper `run()` promisificado retornando `{ lastID, changes }` |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| POST | /api/checkout | src/AppManager.js:28 |
| GET | /api/admin/financial-report | src/AppManager.js:80 |
| DELETE | /api/users/:id | src/AppManager.js:131 |

## Proposed Target Structure
```
ecommerce-api-legacy/
├── package.json                  # "start": "node src/server.js"
├── .env.example
└── src/
    ├── app.js                    # createApp(deps): express.json, rotas, error handler
    ├── server.js                 # config + conexão + schema + listen
    ├── errors.js                 # AppError, ValidationError, NotFoundError, UnauthorizedError
    ├── config/
    │   ├── index.js              # process.env (PORT, PAYMENT_GATEWAY_KEY, ADMIN_TOKEN, DB_PATH)
    │   └── constants.js          # PAYMENT_STATUS, APPROVED_CARD_PREFIX
    ├── database/
    │   ├── connection.js         # sqlite3 + run/get/all/transaction promisificados
    │   └── schema.js             # CREATE TABLE + seed (senha com hash)
    ├── models/
    │   ├── userModel.js
    │   ├── courseModel.js
    │   ├── enrollmentModel.js
    │   ├── paymentModel.js
    │   ├── auditLogModel.js
    │   └── reportModel.js        # query agregada com JOIN
    ├── services/
    │   ├── passwordService.js    # crypto.scrypt + salt
    │   └── paymentService.js     # aprovação do cartão
    ├── controllers/
    │   ├── checkoutController.js
    │   ├── reportController.js
    │   └── userController.js
    ├── routes/
    │   ├── checkoutRoutes.js
    │   ├── adminRoutes.js
    │   └── userRoutes.js
    ├── middlewares/
    │   ├── auth.js               # requireAdmin (ADMIN_TOKEN)
    │   └── errorHandler.js
    └── utils/
        ├── asyncHandler.js
        └── logger.js
```

================================
Total: 15 findings
================================
