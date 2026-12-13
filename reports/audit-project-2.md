================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Database: SQLite em memória (`:memory:`) via sqlite3 cru (API de callbacks)
Files:   3 analyzed | ~180 lines of code
Architecture: Monolito sem camadas — `AppManager.js` cria conexão, schema, seed e registra rotas com SQL e regra de negócio inline
Date:    2026-12-13

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 4 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 3 | F-06, F-07, F-08 |
| MEDIUM | 4 | F-09, F-10, F-11, F-12 |
| LOW | 3 | F-13, F-14, F-15 |

## Findings

### F-01 [CRITICAL] Credenciais e chave de pagamento de produção hardcoded
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded
- **File:** src/utils.js:2-6
- **Description:** Objeto `config` com segredos literais versionados: `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"`, além de `dbUser`, `smtpUser` e `port: 3000` fixos, sem leitura de `process.env`.
- **Impact:** Qualquer pessoa com acesso ao repositório obtém credenciais de produção (banco e gateway de pagamento); impossível trocar segredos por ambiente sem alterar código.
- **Recommendation:** Mover para `src/config/index.js` lendo `process.env`, sem defaults secretos (vazio ou gerado em runtime com aviso), e documentar em `.env.example` (Playbook P-02).

### F-02 [CRITICAL] Senhas armazenadas com "hash" caseiro reversível e senha padrão
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** src/utils.js:17-23; src/AppManager.js:18,68
- **Description:** `badCrypto` repete `Buffer.from(pwd).toString('base64').substring(0, 2)` 10000 vezes e trunca em 10 caracteres — é base64 dos 2 primeiros caracteres, sem salt. O checkout usa `badCrypto(p || "123456")` (senha padrão silenciosa) e o seed grava `pass` em texto puro (`'123'`).
- **Impact:** Senhas triviais de reverter/colidir (todas as senhas com os mesmos 2 primeiros caracteres geram o mesmo "hash"); vazamento do banco expõe credenciais; usuários criados sem senha recebem uma senha conhecida.
- **Recommendation:** Substituir por `crypto.scrypt` com salt aleatório (stdlib do Node) em um `passwordService`; não inventar senha padrão; aplicar hash também ao seed (Playbook P-04).

### F-03 [CRITICAL] Número de cartão e chave do gateway escritos em log
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** src/AppManager.js:45
- **Description:** `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` registra o PAN completo e a chave live do gateway a cada checkout.
- **Impact:** Violação de PCI-DSS; qualquer acesso a logs expõe cartões de clientes e a chave de pagamento.
- **Recommendation:** Nunca logar PAN nem segredos; no máximo últimos 4 dígitos via logger estruturado, dentro de um `paymentService` (Playbook P-05).

### F-04 [CRITICAL] Relatório financeiro e exclusão de usuários sem autenticação
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** src/AppManager.js:80,131-136
- **Description:** `GET /api/admin/financial-report` expõe receita e nomes de alunos e `DELETE /api/users/:id` remove qualquer usuário — nenhum dos dois verifica identidade ou perfil.
- **Impact:** Qualquer cliente anônimo lê dados financeiros/pessoais e apaga contas.
- **Recommendation:** Middleware `auth.js` exigindo token administrativo (lido de `ADMIN_TOKEN` no ambiente) nas rotas administrativas (Playbook P-06).

### F-05 [CRITICAL] God Class `AppManager`
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** src/AppManager.js:1-141
- **Description:** A classe acumula conexão (`new sqlite3.Database(':memory:')`, linha 7), schema (12-16), seed (18-21), registro de rotas (25-137), validação de request (29-35), regra de pagamento (46), criação de usuário (66-72), auditoria (57), relatório financeiro (80-129) e exclusão de usuário (131-136), atendendo os domínios usuários, cursos, matrículas, pagamentos e relatórios.
- **Impact:** Impossível testar ou alterar uma parte isoladamente; toda mudança toca o mesmo arquivo; nenhuma reutilização.
- **Recommendation:** Decompor em `config/`, `database/`, `models/`, `services/`, `controllers/`, `routes/`, `middlewares/` com `app.js` como composition root (Playbook P-03).

### F-06 [HIGH] Regras de negócio dentro dos handlers de rota
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** src/AppManager.js:28-78,80-129
- **Description:** O handler de checkout (50 linhas) faz validação, busca de curso, criação de usuário, aprovação de pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`, linha 46), matrícula, pagamento e auditoria. O handler do relatório calcula receita (`courseData.revenue += payment.amount`, linha 109) e serializa.
- **Impact:** Regras de pagamento e de receita não são testáveis nem reutilizáveis; trocar o gateway exige mexer na rota.
- **Recommendation:** Extrair `checkoutController`/`reportController` com a orquestração e um `paymentService` para a decisão de pagamento; rotas apenas fazem binding HTTP (Playbook P-09).

### F-07 [HIGH] Checkout multi-etapa sem transação e callback hell
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação / callback hell
- **File:** src/AppManager.js:37-77,50-63,86-122,133-135
- **Description:** Criação de usuário → matrícula → pagamento → audit log são `INSERT`s encadeados em 6 níveis de callback sem `BEGIN/COMMIT/ROLLBACK`; uma falha no pagamento deixa matrícula órfã. O relatório usa contadores manuais (`coursesPending`, `enrPending`) e responde de callbacks diferentes. O `DELETE` apaga o usuário sem tratar matrículas/pagamentos (a própria resposta admite: "ficaram sujos no banco").
- **Impact:** Inconsistência de dados (matrícula sem pagamento, pagamentos órfãos); fluxo difícil de seguir e propenso a respostas duplicadas/ausentes.
- **Recommendation:** Promisificar o acesso ao banco, usar `async/await` e envolver checkout e exclusão em transação única (Playbook P-10).

### F-08 [HIGH] Estado global mutável exportado e sem uso real
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** src/utils.js:9-10,12-15,25; src/AppManager.js:2,7,59; src/app.js:8
- **Description:** `let globalCache = {}` e `let totalRevenue = 0` são estado de módulo exportado; `logAndCache` muta o cache global a cada checkout (linha 59) sem que ninguém o leia. A conexão com o banco é criada dentro do construtor de `AppManager` (linha 7), sem injeção.
- **Impact:** Vazamento de memória (cache cresce sem limite), estado compartilhado imprevisível e impossibilidade de substituir o banco em testes.
- **Recommendation:** Remover o cache global morto; criar a conexão no composition root e injetá-la em models/controllers (Playbook P-11).

### F-09 [MEDIUM] Query N+1 no relatório financeiro
- **Anti-pattern:** AP-11 Query N+1
- **File:** src/AppManager.js:89-106
- **Description:** Para cada curso executa `SELECT * FROM enrollments WHERE course_id = ?` (linha 92) e, para cada matrícula, `SELECT name, email FROM users WHERE id = ?` (104) e `SELECT amount, status FROM payments WHERE enrollment_id = ?` (106).
- **Impact:** 1 + C + 2·E queries por request; cresce linearmente com matrículas.
- **Recommendation:** Uma query com `LEFT JOIN` courses/enrollments/users/payments e agregação em memória no model (Playbook P-07).

### F-10 [MEDIUM] Erros dispersos, em texto solto e callbacks que ignoram `err`
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** src/AppManager.js:35,38,41,48,51,55,57,70,84,92,104,106,133-135
- **Description:** Cada rota responde erros como texto livre (`res.status(500).send("Erro DB")`, `"Bad Request"`, `"Erro Matrícula"`). Erro de banco vira 404 em `if (err || !course)` (38). Callbacks ignoram `err` (57, 92, 104, 106, 133) — em 92 um erro levaria a `enrollments.length` sobre `undefined`, derrubando o processo; o `DELETE` responde sucesso mesmo com falha. Não há middleware `(err, req, res, next)`.
- **Impact:** Formato de erro inconsistente, falhas silenciosas e possível crash do servidor.
- **Recommendation:** Classes de erro + middleware central `errorHandler.js` com corpo padronizado (Playbook P-08).

### F-11 [MEDIUM] Validação de entrada frágil no checkout e na exclusão
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** src/AppManager.js:29-35,46,68,132
- **Description:** Só verifica presença (`if (!u || !e || !cid || !cc)`); não checa tipos. `card` numérico faz `cc.startsWith` lançar `TypeError` dentro de callback do sqlite (exceção não capturada derruba o processo). `pwd` ausente é aceito silenciosamente (linha 68). `:id` do DELETE não é validado (132).
- **Impact:** Um único request malformado pode derrubar a API; dados inválidos chegam ao banco.
- **Recommendation:** Função de validação no controller (tipos string/inteiro, obrigatoriedade de `pwd`) lançando erro 400 tratado pelo handler central (Playbook P-15).

### F-12 [MEDIUM] API de callbacks do sqlite3 e `const self = this`
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** src/AppManager.js:11-21,26,37-136
- **Description:** Todo acesso usa a API de callbacks (`db.get(sql, params, (err, row) => ...)`), com `function(err) { this.lastID }` e o idiom obsoleto `const self = this` (linha 26) para recuperar o contexto.
- **Impact:** Base do callback hell (F-07) e da perda de erros (F-10).
- **Recommendation:** Wrappers promisificados (`run/get/all`) em `database/connection.js` e `async/await` (Playbook P-12).

### F-13 [LOW] Magic numbers e strings de status soltas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** src/utils.js:6,19,22; src/AppManager.js:21,46,48,68,108
- **Description:** Porta `3000`, `10000` iterações e `substring(0, 10)`, prefixo `"4"` de cartão aprovado, statuses `'PAID'`/`'DENIED'` repetidos e senha padrão `"123456"`.
- **Impact:** Regras implícitas e difíceis de alterar com segurança.
- **Recommendation:** Constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) e porta via config (Playbook P-13).

### F-14 [LOW] `console.log` como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** src/utils.js:13; src/AppManager.js:45; src/app.js:13
- **Description:** Eventos de aplicação registrados com `console.log` (`[LOG] Salvando no cache`, processamento de cartão, boot).
- **Impact:** Sem níveis nem estrutura; facilita o vazamento de dados sensíveis (F-03).
- **Recommendation:** Logger mínimo com níveis em um único módulo, sem dados sensíveis (Playbook P-14).

### F-15 [LOW] Nomes crípticos, imports mortos e código morto
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** src/AppManager.js:2,29-33; src/utils.js:9-15,25; src/app.js:13
- **Description:** Variáveis `u`, `e`, `p`, `cid`, `cc`; `totalRevenue` importado e nunca usado (AppManager.js:2); `globalCache`/`logAndCache` escrevem um cache nunca lido; mensagem de boot "Frankenstein LMS". Os campos de API `usr`/`eml`/`pwd`/`c_id` também são crípticos, mas fazem parte do contrato e serão mantidos.
- **Impact:** Leitura difícil e ruído de código morto.
- **Recommendation:** Nomes descritivos internamente, remover imports e código morto (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| src/AppManager.js:11-21,37-136 | API de callbacks do `sqlite3` (`db.run/get/all(sql, params, cb)`) | Wrappers promisificados + `async`/`await` |
| src/AppManager.js:26 | `const self = this` | Arrow functions / `async` funções sem rebinding de contexto |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| POST | /api/checkout | src/AppManager.js:28 |
| GET | /api/admin/financial-report | src/AppManager.js:80 |
| DELETE | /api/users/:id | src/AppManager.js:131 |

## Proposed Target Structure
```
ecommerce-api-legacy/
├── package.json                 # "start": "node src/app.js" (inalterado)
├── .env.example
└── src/
    ├── app.js                   # entry point: carrega config, initDb, createApp, listen
    ├── server.js                # createApp(deps): express.json, rotas, error handler
    ├── config/
    │   └── index.js             # process.env (PORT, PAYMENT_GATEWAY_KEY, ADMIN_TOKEN, ...)
    ├── database/
    │   ├── connection.js        # sqlite3 :memory: + run/get/all/transaction promisificados
    │   └── schema.js            # CREATE TABLE + seed
    ├── models/
    │   ├── userModel.js
    │   ├── courseModel.js
    │   ├── enrollmentModel.js   # matrícula + pagamento + relatório (JOIN)
    │   └── auditLogModel.js
    ├── services/
    │   ├── paymentService.js    # decisão PAID/DENIED, sem logar PAN/chave
    │   └── passwordService.js   # crypto.scrypt + salt
    ├── controllers/
    │   ├── checkoutController.js
    │   ├── reportController.js
    │   └── userController.js
    ├── routes/
    │   ├── checkoutRoutes.js
    │   ├── adminRoutes.js
    │   └── userRoutes.js
    ├── middlewares/
    │   ├── errorHandler.js
    │   └── auth.js              # exige token administrativo
    └── utils/
        └── logger.js
```

================================
Total: 15 findings
================================
