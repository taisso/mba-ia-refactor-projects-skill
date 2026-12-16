================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js v26) + Express ^4.18.2 (4.22.1 instalado)
Domain:  LMS com checkout de cursos (usuários, cursos, matrículas, pagamentos, logs de auditoria)
Database: SQLite em memória (`:memory:`) via sqlite3 cru (API de callbacks)
Files:   3 analyzed | ~180 lines of code
Architecture: Monolito sem camadas — `AppManager.js` cria conexão, schema, seed e registra todas as rotas com SQL e regra de negócio inline
Date:    2026-12-16

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 5 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 5 | F-01, F-02, F-03, F-04, F-05 |
| HIGH | 5 | F-06, F-07, F-08, F-09, F-10 |
| MEDIUM | 5 | F-11, F-12, F-13, F-14, F-15 |
| LOW | 3 | F-16, F-17, F-18 |

## Findings

### F-01 [CRITICAL] Relatório financeiro e exclusão de usuários sem autenticação
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** src/AppManager.js:80,131-136
- **Description:** `app.get('/api/admin/financial-report', ...)` e `app.delete('/api/users/:id', ...)` não verificam identidade nem perfil. O relatório devolve receita por curso e o nome de cada aluno com o valor pago; a exclusão apaga qualquer usuário pelo id da URL.
- **Impact:** cliente anônimo envia `GET /api/admin/financial-report` e recebe 200 com a receita e a lista nominal de alunos/valores pagos; cliente anônimo envia `DELETE /api/users/1` e apaga a conta do usuário 1 (200).
- **Recommendation:** Introduzir autenticação por token e um middleware de autorização (Playbook P-06). Matriz de acesso: `GET /api/admin/financial-report` → admin; `DELETE /api/users/:id` → admin; `POST /api/checkout` → público (é o cadastro implícito + compra; a verificação de identidade de conta existente está em F-06). Como o projeto não tem login, a credencial de admin é um token lido do ambiente (`ADMIN_TOKEN`, enviado como `Authorization: Bearer <token>`), comparado em tempo constante; sem token configurado, gerar um aleatório em runtime e avisar no log.

### F-02 [CRITICAL] Segredos e credenciais hardcoded
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded
- **File:** src/utils.js:2-6; src/AppManager.js:18
- **Description:** `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"`, `dbUser: "admin_master"`, `smtpUser: "no-reply@fullcycle.com.br"` e `port: 3000` fixos no código; o seed grava o usuário real `leonan@fullcycle.com.br` com senha `'123'`.
- **Impact:** qualquer pessoa com acesso ao repositório obtém a chave de produção do gateway de pagamento e a senha do banco; a senha do seed `123` dá acesso à conta `leonan@fullcycle.com.br`; trocar credenciais exige alterar código e redeploy.
- **Recommendation:** Mover segredos e parâmetros para `src/config/index.js` lendo `process.env` sem defaults secretos, criar `.env.example` com chaves vazias, e fazer o seed gravar a senha já com hash (Playbook P-02).

### F-03 [CRITICAL] Número do cartão e chave do gateway gravados em log
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** src/AppManager.js:45
- **Description:** `` console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`) `` escreve o número completo do cartão e a chave `pk_live` no stdout a cada checkout.
- **Impact:** cliente faz `POST /api/checkout` com `card` e o PAN completo + a chave do gateway aparecem em texto no log do servidor (violação PCI-DSS; qualquer um com acesso aos logs captura cartões e a chave).
- **Recommendation:** Remover o log de dados sensíveis; no máximo registrar os 4 últimos dígitos mascarados, sem a chave (Playbook P-05).

### F-04 [CRITICAL] "Hash" caseiro de senha e senha default previsível
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** src/utils.js:17-23; src/AppManager.js:18,68
- **Description:** `badCrypto` concatena `Buffer.from(pwd).toString('base64').substring(0, 2)` 10000 vezes e corta em 10 caracteres — o resultado é só o prefixo base64 da senha repetido, reversível e sem salt; o seed guarda `'123'` em texto puro; sem `pwd`, a conta é criada com a senha `"123456"` (`badCrypto(p || "123456")`).
- **Impact:** quem lê a tabela `users` recupera o início da senha de cada conta (senhas iguais → hashes iguais; `badCrypto("senhaforte")` = `c2c2c2c2c2`); a senha do seed está em claro; contas criadas sem `pwd` ficam com a senha conhecida `123456`.
- **Recommendation:** Criar `services/passwordService.js` com `crypto.scrypt` + salt aleatório e comparação com `timingSafeEqual`; aplicar no checkout e no seed; tornar `pwd` obrigatório para criar conta, sem senha default (Playbook P-04).

### F-05 [CRITICAL] God Class `AppManager`
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** src/AppManager.js:1-141
- **Description:** A classe abre a conexão (`new sqlite3.Database(':memory:')`, linha 7), cria o schema (12-16), faz o seed (18-21), registra todas as rotas (25-137), valida requests (35), decide pagamento (46), integra com gateway (45), calcula o relatório financeiro (89-122) e exclui usuários (131-136) — domínios de checkout, relatório e usuários no mesmo arquivo.
- **Impact:** qualquer mudança (nova rota, troca do banco, regra de pagamento) mexe no mesmo arquivo; nenhuma regra é testável sem subir HTTP + banco.
- **Recommendation:** Decompor em `config/`, `database/` (connection + schema/seed), `models/` por tabela, `controllers/` (checkout, report, user), `services/` (pagamento, senha), `routes/` e `middlewares/` (Playbook P-03).

### F-06 [HIGH] Checkout usa conta existente sem conferir a senha
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** src/AppManager.js:40,66-75
- **Description:** O checkout busca o usuário por `email` (`SELECT id FROM users WHERE email = ?`) e, se existir, `processPaymentAndEnroll(user.id)` sem verificar `pwd`.
- **Impact:** cliente anônimo envia `POST /api/checkout` com `eml: "leonan@fullcycle.com.br"` e qualquer `pwd` e cria matrícula + pagamento em nome da conta do Leonan (200).
- **Recommendation:** Matriz de acesso: `POST /api/checkout` → público para e-mail novo (cria a conta); com e-mail já cadastrado → exige `pwd` que confira com o hash da conta, senão 401 (Playbook P-06).

### F-07 [HIGH] Exclusão de usuário deixa matrículas e pagamentos órfãos
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação
- **File:** src/AppManager.js:131-136
- **Description:** `DELETE FROM users WHERE id = ?` sem tratar `enrollments.user_id` (linha 14) e `payments.enrollment_id` (linha 15); o `err` é ignorado e a resposta admite o defeito: `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."`.
- **Impact:** admin envia `DELETE /api/users/1` e as matrículas e pagamentos do usuário 1 continuam no banco (relatório passa a listar `student: 'Unknown'` com valor pago); erro no DELETE ainda responde sucesso; excluir um id inexistente responde 200.
- **Recommendation:** Apagar `payments` das matrículas do usuário, `enrollments` e `users` na mesma transação (BEGIN/COMMIT/ROLLBACK), devolver 404 para id inexistente e uma mensagem de sucesso honesta (Playbook P-10b).

### F-08 [HIGH] Checkout multi-etapa sem transação e em callback hell
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação / callback hell
- **File:** src/AppManager.js:37-77,50-61,66-72,83-128
- **Description:** Criação de usuário (69), matrícula (50), pagamento (54) e audit log (57) são `INSERT`s independentes em callbacks aninhados 6 níveis; a conta é criada antes da decisão de pagamento (46-48). O relatório (83-128) usa contadores manuais `coursesPending`/`enrPending` para saber quando responder.
- **Impact:** se o `INSERT` em `payments` falhar, a matrícula fica gravada sem pagamento (aluno matriculado sem pagar); checkout com e-mail novo e cartão recusado responde 400 mas cria a conta mesmo assim; falha no audit log é ignorada e o checkout fica sem trilha de auditoria.
- **Recommendation:** Reescrever com `async/await` sobre helpers promisificados e executar usuário + matrícula + pagamento + audit log em uma única transação, decidindo o pagamento antes de qualquer escrita (Playbook P-10).

### F-09 [HIGH] Regra de negócio e integração de pagamento dentro das rotas
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** src/AppManager.js:28-78,46,80-129
- **Description:** O handler de checkout (50 linhas) valida, consulta, cria conta, decide pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`), grava e serializa; o handler do relatório (50 linhas) calcula receita (`courseData.revenue += payment.amount`) e monta a resposta.
- **Impact:** a regra de aprovação de pagamento e o cálculo de receita não podem ser testados nem trocados (gateway real) sem mexer no handler HTTP.
- **Recommendation:** Mover fluxo para `controllers/checkoutController.js` e `controllers/reportController.js`, a decisão de pagamento para `services/paymentService.js`, e deixar as rotas só com binding HTTP (Playbook P-09).

### F-10 [HIGH] Estado global mutável e dependências sem injeção
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** src/utils.js:9-10,12-15,25; src/AppManager.js:2,7
- **Description:** `let globalCache = {}` e `let totalRevenue = 0` são módulo-globais exportados; `logAndCache` grava em `globalCache` a cada checkout sem limite nem leitura; `totalRevenue` é exportado como cópia primitiva e importado sem uso; o banco é criado dentro do construtor (`new sqlite3.Database(':memory:')`), sem possibilidade de injeção.
- **Impact:** o cache cresce a cada checkout sem nunca ser lido (vazamento de memória); testes não conseguem substituir o banco nem isolar estado entre execuções.
- **Recommendation:** Remover o cache e o contador globais sem uso; criar a conexão em `database/connection.js` e injetá-la via `createApp({ db })` no composition root (Playbook P-11).

### F-11 [MEDIUM] Query N+1 no relatório financeiro
- **Anti-pattern:** AP-11 Query N+1
- **File:** src/AppManager.js:89,92,102,104,106
- **Description:** Para cada curso, `SELECT * FROM enrollments WHERE course_id = ?`; para cada matrícula, `SELECT ... FROM users` e `SELECT ... FROM payments` — 1 + C + 2·M queries.
- **Impact:** o tempo do relatório cresce linearmente com o número de matrículas.
- **Recommendation:** Uma única query com `LEFT JOIN` courses → enrollments → users → payments e agregação em memória (Playbook P-07).

### F-12 [MEDIUM] Erros ignorados e respostas de erro inconsistentes
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** src/AppManager.js:35,38,41,48,51,55,57,70,84,92-93,104,106,133-135
- **Description:** Erros respondidos como texto solto (`"Bad Request"`, `"Erro DB"`, `"Erro Matrícula"`); `err` ignorado nos callbacks das linhas 57, 92, 104, 106 e 133; em 92-93 um erro deixa `enrollments` `undefined` e `enrollments.length` lança fora de qualquer handler; erro de banco em 38 vira 404. Não existe middleware `(err, req, res, next)`.
- **Impact:** falhas de banco derrubam o processo ou viram respostas enganosas; clientes não têm formato de erro previsível.
- **Recommendation:** Classes de erro de domínio + middleware central de erros com corpo JSON padronizado (Playbook P-08).

### F-13 [MEDIUM] Validação de entrada ausente no checkout e na exclusão
- **Anti-pattern:** AP-13 Validação de entrada ausente
- **File:** src/AppManager.js:29-35,46,68,132
- **Description:** Só há checagem de presença (`if (!u || !e || !cid || !cc)`); `card` não é validado como string (`cc.startsWith` lança `TypeError` se vier número, dentro de callback do sqlite); `eml` sem formato; `pwd` opcional; `:id` não é validado como inteiro.
- **Impact:** `POST /api/checkout` com `"card": 4111` derruba o processo (exceção não capturada em callback); e-mails inválidos e contas sem senha são criados.
- **Recommendation:** Validador do payload de checkout (tipos, formato de e-mail, `c_id` inteiro, `card` string numérica, `pwd` obrigatório para conta nova) e do `:id` (Playbook P-15).

### F-14 [MEDIUM] APIs obsoletas: callbacks do sqlite3 e `const self = this`
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** src/AppManager.js:26,37,40,50,54,57,69,83,92,104,106,133
- **Description:** Todo acesso usa a API de callbacks do `sqlite3` e o alias `const self = this` para escapar do `function(err)` que expõe `this.lastID`.
- **Impact:** impede `async/await` e transações legíveis; força o aninhamento descrito em F-08.
- **Recommendation:** Helpers promisificados (`run/get/all`) em `database/connection.js` e arrow functions (Playbook P-12).

### F-15 [MEDIUM] Lógica de finalização do relatório duplicada
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** src/AppManager.js:96-98,119-121
- **Description:** O bloco `report.push(courseData); coursesPending--; if (coursesPending === 0) res.json(report);` aparece duas vezes.
- **Impact:** qualquer ajuste no fechamento do relatório precisa ser repetido nos dois ramos; esquecer um gera resposta dupla ou nunca enviada.
- **Recommendation:** Montar o relatório em uma função única do controller a partir do resultado agregado (Playbook P-15).

### F-16 [LOW] Magic numbers e strings de status soltas
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** src/AppManager.js:21,46,48,68,108; src/utils.js:6,19-22
- **Description:** Regra de aprovação `"4"`, status `'PAID'`/`"DENIED"` repetidos, senha default `"123456"`, porta `3000`, `10000`/`2`/`10` no "hash".
- **Impact:** regras e status ficam espalhados e sujeitos a divergência.
- **Recommendation:** Constantes nomeadas (`PAYMENT_STATUS`, prefixo aprovado) e porta via config (Playbook P-13).

### F-17 [LOW] `console.log` como logging
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** src/app.js:13; src/utils.js:13; src/AppManager.js:45
- **Description:** Eventos registrados com `console.log` sem nível nem estrutura.
- **Impact:** impossível filtrar por nível ou silenciar em testes.
- **Recommendation:** Logger mínimo com níveis em `utils/logger.js` (Playbook P-14).

### F-18 [LOW] Nomes ruins, código morto e estilo obsoleto
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** src/AppManager.js:2,5-8,29-33; src/utils.js:2,5,9-10,17,25
- **Description:** Variáveis `u`, `e`, `p`, `cid`, `cc`; `totalRevenue` importado sem uso; `dbUser`, `smtpUser`, `globalCache` nunca lidos; construtor com linha vazia; nomes `AppManager`, `utils`, `badCrypto`.
- **Impact:** leitura difícil e código morto que sugere funcionalidades inexistentes.
- **Recommendation:** Nomes descritivos internamente (mantendo os campos `usr`/`eml`/`pwd`/`c_id`/`card` do contrato) e remoção do código morto (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| src/AppManager.js:37,40,50,54,57,69,83,92,104,106,133 | API de callbacks do `sqlite3` (`db.get/all/run(sql, params, cb)`) | Helpers promisificados + `async/await` |
| src/AppManager.js:26 | `const self = this` | Arrow functions / valores retornados pelo helper `run` |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| POST | /api/checkout | src/AppManager.js:28 |
| GET | /api/admin/financial-report | src/AppManager.js:80 |
| DELETE | /api/users/:id | src/AppManager.js:131 |

## Proposed Target Structure
```
ecommerce-api-legacy/
├── package.json                  # "start": "node src/app.js" mantido
├── .env.example
└── src/
    ├── app.js                    # entry point: lê config, abre o banco, chama listen
    ├── server.js                 # createApp({ db, config }): composition root
    ├── config/
    │   ├── index.js              # process.env + defaults seguros
    │   └── constants.js          # PAYMENT_STATUS, regras de aprovação
    ├── database/
    │   ├── connection.js         # sqlite3 promisificado (run/get/all/transaction)
    │   └── schema.js             # CREATE TABLE + seed (senha com hash)
    ├── models/
    │   ├── userModel.js
    │   ├── courseModel.js
    │   ├── enrollmentModel.js
    │   ├── paymentModel.js
    │   ├── auditLogModel.js
    │   └── reportModel.js        # query agregada com JOIN
    ├── controllers/
    │   ├── checkoutController.js
    │   ├── reportController.js
    │   └── userController.js
    ├── services/
    │   ├── paymentService.js
    │   └── passwordService.js    # crypto.scrypt
    ├── routes/
    │   ├── checkoutRoutes.js
    │   ├── adminRoutes.js
    │   └── userRoutes.js
    ├── middlewares/
    │   ├── auth.js               # requireAdmin (Bearer ADMIN_TOKEN)
    │   └── errorHandler.js
    ├── errors.js
    └── utils/
        ├── asyncHandler.js
        └── logger.js
```

================================
Total: 18 findings
================================
