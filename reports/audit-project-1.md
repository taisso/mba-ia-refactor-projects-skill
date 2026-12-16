================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.12 + Flask 3.1.1 (flask-cors 5.0.1)
Domain:  E-commerce API (produtos, usuários, pedidos/itens de pedido, relatório de vendas)
Database: SQLite via sqlite3 cru (SQL concatenado, conexão global única)
Files:   4 analyzed | ~780 lines of code
Architecture: Camadas nominais — `models.py` mistura SQL, regra de negócio e serialização de 4 domínios; `app.py` define handlers com SQL direto
Date:    2026-12-16

## Summary
CRITICAL: 6 | HIGH: 4 | MEDIUM: 5 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 6 | F-01, F-02, F-03, F-04, F-05, F-06 |
| HIGH | 4 | F-07, F-08, F-09, F-10 |
| MEDIUM | 5 | F-11, F-12, F-13, F-14, F-15 |
| LOW | 3 | F-16, F-17, F-18 |

## Findings

### F-01 [CRITICAL] SQL Injection em praticamente todas as queries
- **Anti-pattern:** AP-01 SQL Injection
- **File:** models.py:28,48-49,58-60,68,92,110,127-128,140,149-150,155,158-160,164-165,174,188,192,220,224,280,291,293,295,297
- **Description:** Todas as queries com parâmetro são montadas por concatenação de strings vindas do request, ex.: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` (login), `" AND (nome LIKE '%" + termo + "%' ..."` (busca) e `"UPDATE pedidos SET status = '" + novo_status + "'..."`. No checkout, `produto_id` entra cru em `SELECT`, `INSERT` e `UPDATE ... WHERE id = " + str(item["produto_id"])`.
- **Impact:** Cliente anônimo faz `POST /login` com `{"email":"admin@loja.com' --","senha":"x"}` e recebe 200 logado como Admin; `GET /produtos/busca?q=' UNION SELECT id,nome,email,senha,0,tipo,0,criado_em FROM usuarios --` devolve e-mails e senhas de todos os usuários; `POST /pedidos` com `produto_id: "1 OR 1=1"` decrementa o estoque de **todos** os produtos.
- **Recommendation:** Reescrever todas as queries com placeholders `?` e valores em tupla, inclusive a busca dinâmica (lista de cláusulas + lista de parâmetros, `LIKE ?` com `%termo%` no parâmetro) (Playbook P-01).

### F-02 [CRITICAL] Endpoints administrativos perigosos e anônimos (SQL arbitrário e reset do banco)
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** app.py:59-78; app.py:47-57
- **Description:** `POST /admin/query` executa `cursor.execute(query)` com o SQL recebido em `dados.get("sql")` e faz `db.commit()`; `POST /admin/reset-db` apaga `itens_pedido`, `pedidos`, `produtos` e `usuarios`. Nenhum dos dois verifica identidade.
- **Impact:** Cliente anônimo envia `POST /admin/query {"sql":"SELECT email, senha FROM usuarios"}` e recebe 200 com todas as credenciais; cliente anônimo envia `POST /admin/query {"sql":"UPDATE usuarios SET tipo='admin' WHERE id=2"}` e se promove a admin; cliente anônimo envia `POST /admin/reset-db` e recebe 200 com o banco inteiro apagado.
- **Recommendation:** Matriz de acesso (P-06): `POST /admin/query` → **removido** (execução de SQL arbitrário não tem uso legítimo numa API); `POST /admin/reset-db` → admin (token válido de usuário `tipo = 'admin'`) (Playbook P-06).

### F-03 [CRITICAL] Senhas armazenadas e comparadas em texto puro
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** models.py:110,127-128; database.py:76-78
- **Description:** `criar_usuario` grava `senha` como recebida (`"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" + ... + senha + ...`), o login compara `AND senha = '" + senha + "'` no SQL e o seed grava `"admin123"`, `"123456"`, `"senha123"` em claro.
- **Impact:** Quem lê a tabela `usuarios` (via F-01, F-02, F-04 ou cópia do `loja.db`) obtém a senha real de todos os usuários: `SELECT senha FROM usuarios WHERE email='admin@loja.com'` devolve `admin123`; usuários novos cadastrados via `POST /usuarios` também ficam com a senha legível no banco.
- **Recommendation:** Hash com salt e algoritmo lento (`werkzeug.security.generate_password_hash` / `check_password_hash`, scrypt) no cadastro e no seed; login busca o usuário por e-mail e verifica o hash em código; migrar no boot as senhas legadas ainda em texto puro (Playbook P-04).

### F-04 [CRITICAL] Senhas e segredos expostos nas respostas
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** models.py:83,99; controllers.py:286-289
- **Description:** A serialização de usuário inclui `"senha": row["senha"]` (usada por `GET /usuarios` e `GET /usuarios/<id>`); `GET /health` devolve `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"`, `"debug": True`.
- **Impact:** Cliente anônimo chama `GET /usuarios` e recebe a senha de todos os usuários (inclusive do admin); cliente anônimo chama `GET /health` e recebe a `SECRET_KEY` da aplicação (permite forjar sessões/tokens assinados com ela).
- **Recommendation:** Remover `senha` de toda serialização de usuário (`to_dict` sem campos sensíveis); `GET /health` devolve só status, conexão e contagens, sem `secret_key`, `db_path` nem `debug` (Playbook P-05).

### F-05 [CRITICAL] Segredo hardcoded, debug ligado e senhas de seed no código
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded e debug ligado
- **File:** app.py:7,8,88; controllers.py:289; database.py:76-78
- **Description:** `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`, `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)`; o segredo está duplicado em `controllers.py:289`; credenciais de seed (`"admin@loja.com", "admin123"`) fixas no código.
- **Impact:** Qualquer pessoa com acesso ao repositório conhece a `SECRET_KEY` e a senha do admin (`POST /login {"email":"admin@loja.com","senha":"admin123"}` → 200 em qualquer ambiente); debug ligado com `host="0.0.0.0"` expõe o debugger interativo do Werkzeug (execução de código) na rede.
- **Recommendation:** `SECRET_KEY`, `DEBUG`, `HOST`, `PORT`, `DATABASE_PATH` e senhas de seed lidos do ambiente (`config/settings.py` + `.env.example`); `SECRET_KEY` ausente → gerado aleatoriamente em runtime com aviso no log; debug desligado por padrão; senhas do seed vindas de variáveis de ambiente, com senha aleatória gerada e logada quando ausentes (Playbook P-02).

### F-06 [CRITICAL] God modules: models.py e controllers.py concentram todos os domínios
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** models.py:1-314; controllers.py:1-292; app.py:47-78
- **Description:** `models.py` atende produtos, usuários, pedidos e relatórios, e mistura acesso a dados, serialização manual, regra de negócio (desconto em `relatorio_vendas`, checagem de estoque e cálculo de total em `criar_pedido`). `controllers.py` mistura validação, notificações (`print("ENVIANDO EMAIL...")`), SQL direto (`health_check` usa `get_db()` e `cursor.execute`) e formatação HTTP para todos os domínios. `app.py` (composition root) define handlers com SQL próprio.
- **Impact:** Manutenção: qualquer mudança em um domínio exige editar arquivos que contêm todos os outros; regras de negócio não são testáveis sem banco e sem Flask (verificação estrutural: `grep -n "def " models.py controllers.py` lista os 4 domínios no mesmo arquivo; `grep -n "cursor.execute" app.py controllers.py` encontra SQL fora da camada de dados).
- **Recommendation:** Separar em `src/models/{produto,usuario,pedido}_model.py`, `src/controllers/{produto,usuario,pedido,relatorio,sistema}_controller.py`, `src/views/*_routes.py` (Blueprints), `src/services/` (notificação, senha, token), `src/middlewares/` e `src/app.py` como composition root sem handlers (Playbook P-03).

### F-07 [HIGH] Autenticação inexistente: login não emite credencial e nenhuma rota verifica identidade
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** controllers.py:167-186; app.py:11-30
- **Description:** `login()` apenas devolve `{"dados": usuario, ...}`; não há token nem sessão, e nenhuma rota consulta credencial. Rotas que leem/alteram dados de outros usuários, catálogo e relatórios financeiros são todas anônimas.
- **Impact:** Cliente anônimo chama `GET /usuarios/1` e lê os dados do admin; cliente anônimo chama `GET /pedidos` e `GET /pedidos/usuario/2` e lê pedidos de terceiros; cliente anônimo envia `POST /pedidos {"usuario_id":2,...}` criando pedido em nome de outro usuário; cliente anônimo envia `PUT /pedidos/1/status {"status":"aprovado"}` e aprova um pedido; cliente anônimo envia `PUT /produtos/1` alterando o preço do produto para 0,01 e `DELETE /produtos/1` removendo-o; cliente anônimo envia `POST /produtos` criando produto; cliente anônimo chama `GET /relatorios/vendas` e lê o faturamento.
- **Recommendation:** `POST /login` emite token assinado (HMAC com `SECRET_KEY`, `itsdangerous` que já vem com o Flask, com expiração) devolvido no campo `token`; middleware valida `Authorization: Bearer <token>`. Matriz de acesso (P-06): `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>` → público (catálogo); `POST /produtos` → admin; `PUT /produtos/<id>` → admin; `DELETE /produtos/<id>` → admin; `GET /usuarios` → admin; `GET /usuarios/<id>` → dono ou admin; `POST /usuarios` → público (cadastro de conta; cria sempre `cliente`); `POST /login` → público; `POST /pedidos` → autenticado, dono do `usuario_id` ou admin; `GET /pedidos` → admin; `GET /pedidos/usuario/<usuario_id>` → dono ou admin; `PUT /pedidos/<id>/status` → admin; `GET /relatorios/vendas` → admin; `GET /health` e `GET /` → público (sem dados sensíveis após F-04) (Playbook P-06).

### F-08 [HIGH] Checkout e exclusão de produto sem integridade transacional
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação
- **File:** models.py:133-169; models.py:65-70; database.py:47-54
- **Description:** `criar_pedido` faz `INSERT INTO pedidos`, depois em loop `INSERT INTO itens_pedido` e `UPDATE produtos SET estoque = estoque - ...`, sem `BEGIN/ROLLBACK`; uma exceção no meio deixa as escritas pendentes na conexão global, e o `commit()` do próximo request as confirma. A checagem de estoque (`produto["estoque"] < item["quantidade"]`) é separada do `UPDATE`, sem decremento condicional. `deletar_produto` faz `DELETE FROM produtos WHERE id = ...` sem tratar `itens_pedido.produto_id` (database.py:50), e os pedidos passam a mostrar `"produto_nome": "Desconhecido"`.
- **Impact:** Um `POST /pedidos` que falha ao gravar um item (ex.: `produto_id` `"1 --"` → 500) deixa o pedido gravado sem itens, e ele aparece em `GET /pedidos` depois do próximo request de escrita; excluir com `DELETE /produtos/<id>` um produto que já foi vendido faz o histórico de pedidos exibir `"produto_nome": "Desconhecido"` (itens órfãos).
- **Recommendation:** F-08a: checkout inteiro (pedido + itens + baixa de estoque) em uma transação com `ROLLBACK` em qualquer erro e baixa condicional `UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` conferindo `rowcount`; F-08b: exclusão de produto vendida não pode orfanar `itens_pedido` — exclusão lógica (`ativo = 0`) quando há itens que o referenciam (o produto some do catálogo e de `GET /produtos/<id>`, mas o histórico preserva o nome), exclusão física só quando não há referências, tudo em transação (Playbook P-10).

### F-09 [HIGH] Regra de negócio espalhada e efeito anunciado não executado ("Devolver estoque")
- **Anti-pattern:** AP-07 Regra de negócio no lugar errado
- **File:** models.py:139-146,256-262,275-283; controllers.py:208-210,247-250
- **Description:** Cálculo de desconto (`if faturamento > 10000: desconto = faturamento * 0.1 ...`) e validação de estoque/total ficam na camada de dados; notificações (`print("ENVIANDO EMAIL: ...")`) são disparadas direto do handler. Ao cancelar, o handler loga `"NOTIFICAÇÃO: Pedido ... cancelado. Devolver estoque."`, mas `atualizar_status_pedido` só faz `UPDATE pedidos SET status` — o estoque nunca é devolvido. O handler também responde 200 para pedido inexistente.
- **Impact:** Cancelar um pedido com `PUT /pedidos/<id>/status {"status":"cancelado"}` não devolve o estoque dos itens (estoque continua reduzido); `PUT /pedidos/9999/status` em pedido inexistente responde 200 "Status atualizado"; manutenção: regras de desconto e notificação não são testáveis sem banco/Flask (verificação estrutural: `grep -n "desconto" models.py`, `grep -n "ENVIANDO" controllers.py`).
- **Recommendation:** F-09a: mover cálculo de desconto e validação de estoque/total para `relatorio_controller`/`pedido_controller` com faixas em config; F-09b: transição para `cancelado` devolve o estoque de cada item na mesma transação da mudança de status (uma única vez; reativar um pedido cancelado volta a baixar o estoque com checagem); F-09c: notificações via `NotificationService` injetado, chamado pelo controller; F-09d: pedido inexistente → 404 (Playbook P-09, P-09b).

### F-10 [HIGH] Conexão global mutável compartilhada entre threads
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** database.py:4-10; controllers.py:3,266-277; app.py:4,49-50,66-67
- **Description:** `db_connection = None` + `global db_connection` + `sqlite3.connect(db_path, check_same_thread=False)`: uma única conexão (e transação) usada por todas as threads do servidor; controllers e `app.py` chamam `get_db()` diretamente.
- **Impact:** Requests concorrentes compartilham a mesma transação: o `commit()` de um request confirma a escrita pendente de outro que falhou (cenário de F-08a); manutenção: impossível substituir o banco em testes sem mexer em variável global (verificação estrutural: `grep -n "global\|check_same_thread" database.py`).
- **Recommendation:** Uma conexão por request em `flask.g`, fechada no `teardown_appcontext`; caminho do banco vindo da config; schema/seed num `init_db(app)` chamado pelo composition root; serviços (notificação, senha, token) criados no `create_app` e acessados via `current_app.extensions` (Playbook P-11).

### F-11 [MEDIUM] Consultas N+1 na listagem de pedidos e no relatório
- **Anti-pattern:** AP-11 Query N+1
- **File:** models.py:177-199,209-231,239-254
- **Description:** Para cada pedido, uma query em `itens_pedido` (`cursor2`) e, para cada item, outra em `produtos` (`cursor3`); o relatório faz um `COUNT(*)` separado por status.
- **Impact:** `GET /pedidos` com N pedidos e M itens executa 1 + N + N·M queries; latência cresce linearmente com o histórico.
- **Recommendation:** Uma query de pedidos + uma query de itens com `LEFT JOIN produtos` filtrada por `pedido_id IN (...)`, agrupando em memória; relatório com `GROUP BY status` (Playbook P-07).

### F-12 [MEDIUM] Tratamento de erro genérico repetido em todos os handlers
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** controllers.py:10-12,21-22,60-62,95-96,108-109,125-126,133-134,143-144,164-165,185-186,218-220,226-227,234-235,254-255,261-262,291-292; app.py:77-78
- **Description:** Cada handler tem `except Exception as e: return jsonify({"erro": str(e)}), 500`; não existe `@app.errorhandler`. Mensagens internas (ex.: `'NoneType' object has no attribute 'get'`, erros do SQLite) vão para o cliente.
- **Impact:** `POST /login` sem corpo JSON responde 500 com a mensagem da exceção interna; detalhes de SQL/stack vazam para o cliente e o formato de erro varia entre rotas.
- **Recommendation:** Exceções de domínio (`ValidationError`, `NotFoundError`, `UnauthorizedError`, `ForbiddenError`) e um error handler central que responde `{"erro": ..., "sucesso": false}` e loga o 500 sem expor detalhes (Playbook P-08).

### F-13 [MEDIUM] Validação de entrada ausente, divergente ou quebradiça
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** controllers.py:26-54,66-90,148-158,169-171,195-201,239-243; models.py:144
- **Description:** `preco < 0` com `preco` string gera `TypeError` (500); `atualizar_produto` não valida tamanho do nome nem categoria, ao contrário de `criar_produto`; `request.get_json()` usado sem tratar `None` em login e status; itens do pedido não validam `produto_id`/`quantidade` (aceita quantidade negativa ou zero); e-mail de cadastro não é validado nem checado contra duplicidade.
- **Impact:** `POST /pedidos` com `quantidade: -5` passa na checagem `estoque < quantidade`, gera total negativo e **aumenta** o estoque; `POST /produtos` com `"preco":"abc"` responde 500; dois cadastros com o mesmo e-mail são aceitos.
- **Recommendation:** Validadores únicos por entidade (`validators.py`) reutilizados em criar/atualizar; tipos numéricos checados; `quantidade` inteira > 0; e-mail único (Playbook P-15).

### F-14 [MEDIUM] Serialização e validação duplicadas
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** models.py:12-21,31-40,304-313; models.py:79-86,95-102; models.py:178-199,211-231; controllers.py:28-50,68-90
- **Description:** O dict de produto é montado à mão 3 vezes, o de usuário 2 vezes e o de pedido com itens 2 vezes (blocos idênticos em `get_pedidos_usuario` e `get_todos_pedidos`); as validações de produto são copiadas entre criar e atualizar.
- **Impact:** Corrigir a serialização (ex.: remover `senha`) exige editar várias cópias; cópias divergem (atualizar não valida categoria).
- **Recommendation:** Uma função `to_dict` por entidade e uma função de montagem de pedidos reutilizada; validador compartilhado (Playbook P-15).

### F-15 [MEDIUM] Debug fixo no código em vez de configuração por ambiente
- **Anti-pattern:** AP-14 Uso de API deprecated / obsoleta
- **File:** app.py:8,88
- **Description:** `app.config["DEBUG"] = True` e `app.run(..., debug=True)` fixos, em vez de `FLASK_DEBUG`/config via ambiente.
- **Impact:** Não há como desligar o debug em produção sem editar código.
- **Recommendation:** Ler `DEBUG` do ambiente (default `False`) na config e passar para `app.run` (Playbook P-12).

### F-16 [LOW] Magic numbers e listas literais
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** models.py:257-262; controllers.py:47-50,52,242,285-286; app.py:88
- **Description:** Faixas de desconto `10000`/`5000`/`1000` e taxas `0.1`/`0.05`/`0.02`; limites de nome `2`/`200`; lista de categorias e de status literais; `"versao": "1.0.0"`, `"ambiente": "producao"`; porta `5000`.
- **Impact:** Regras de negócio escondidas em literais e repetidas; mudar uma faixa exige caçar o número.
- **Recommendation:** Constantes nomeadas em `config/constants.py` (Playbook P-13).

### F-17 [LOW] print() como logging e notificações simuladas
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** controllers.py:8,11,57,61,106,161,179,182,208-210,219,248,250; app.py:56,83-86
- **Description:** Eventos, erros e "envio" de e-mail/SMS/push são `print(...)`.
- **Impact:** Sem nível, sem timestamp, sem como desligar; notificação real não existe.
- **Recommendation:** `logging` com logger por módulo; notificações num `NotificationService` que loga via `logging` (Playbook P-14).

### F-18 [LOW] Imports mortos e nomes que sombreiam builtins
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** models.py:2; database.py:2; models.py:24,63,65,70,89,283; controllers.py:14,56,64,98,136,160
- **Description:** `import sqlite3` em models.py e `import os` em database.py sem uso; parâmetro/variável `id` sombreando o builtin; funções que sempre `return True`.
- **Impact:** Ruído de leitura e retornos sem informação (`atualizar_status_pedido` não diz se o pedido existia).
- **Recommendation:** Remover imports mortos, renomear para `produto_id`/`usuario_id` internamente e retornar `rowcount`/entidade (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| app.py:8,88 | `app.config["DEBUG"] = True` / `app.run(debug=True)` fixos | `DEBUG`/`FLASK_DEBUG` via ambiente (F-15) |

Nenhuma outra API deprecated detectada (`utcnow`, `Model.query.get`, `before_first_request`, `type(x) ==`: sem ocorrências).

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| GET | / | app.py:33 (index) |
| GET | /produtos | controllers.py:5 (listar_produtos) |
| GET | /produtos/busca | controllers.py:111 (buscar_produtos) |
| GET | /produtos/<id> | controllers.py:14 (buscar_produto) |
| POST | /produtos | controllers.py:24 (criar_produto) |
| PUT | /produtos/<id> | controllers.py:64 (atualizar_produto) |
| DELETE | /produtos/<id> | controllers.py:98 (deletar_produto) |
| GET | /usuarios | controllers.py:128 (listar_usuarios) |
| GET | /usuarios/<id> | controllers.py:136 (buscar_usuario) |
| POST | /usuarios | controllers.py:146 (criar_usuario) |
| POST | /login | controllers.py:167 (login) |
| POST | /pedidos | controllers.py:188 (criar_pedido) |
| GET | /pedidos | controllers.py:229 (listar_todos_pedidos) |
| GET | /pedidos/usuario/<usuario_id> | controllers.py:222 (listar_pedidos_usuario) |
| PUT | /pedidos/<pedido_id>/status | controllers.py:237 (atualizar_status_pedido) |
| GET | /relatorios/vendas | controllers.py:257 (relatorio_vendas) |
| GET | /health | controllers.py:264 (health_check) |
| POST | /admin/reset-db | app.py:48 (reset_database) |
| POST | /admin/query | app.py:60 (executar_query) |

## Proposed Target Structure
```
code-smells-project/
├── app.py                          # shim: create_app() + app.run com config do ambiente
├── requirements.txt
├── .env.example
└── src/
    ├── __init__.py
    ├── app.py                      # create_app(): config, banco, services, blueprints, middlewares
    ├── config/
    │   ├── settings.py             # SECRET_KEY, DEBUG, HOST, PORT, DATABASE_PATH, seed via env
    │   └── constants.py            # categorias, status, faixas de desconto, limites
    ├── database.py                 # conexão por request (flask.g), schema, seed, migração de senhas
    ├── errors.py                   # ValidationError, NotFoundError, UnauthorizedError, ForbiddenError
    ├── models/
    │   ├── produto_model.py
    │   ├── usuario_model.py
    │   └── pedido_model.py         # checkout e mudança de status transacionais
    ├── controllers/
    │   ├── validators.py
    │   ├── produto_controller.py
    │   ├── usuario_controller.py
    │   ├── pedido_controller.py
    │   ├── relatorio_controller.py
    │   └── sistema_controller.py
    ├── services/
    │   ├── password_service.py     # hash/verify (werkzeug scrypt)
    │   ├── token_service.py        # token assinado (itsdangerous)
    │   └── notification_service.py
    ├── views/
    │   ├── produto_routes.py
    │   ├── usuario_routes.py
    │   ├── pedido_routes.py
    │   ├── relatorio_routes.py
    │   └── sistema_routes.py       # /, /health, /admin/reset-db
    └── middlewares/
        ├── error_handler.py
        └── auth.py                 # require_auth / require_admin / dono ou admin
```

================================
Total: 18 findings
================================
