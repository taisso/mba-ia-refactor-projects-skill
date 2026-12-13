================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.12 + Flask 3.1.1 (flask-cors 5.0.1)
Database: SQLite via sqlite3 cru (conexão global única, SQL concatenado)
Files:   4 analyzed | ~780 lines of code
Architecture: Camadas nominais — `models.py` mistura acesso a dados de 4 domínios com regra de negócio (estoque, totais, descontos); `app.py` define handlers com SQL cru; sem config, sem error handler central
Date:    2026-12-13

## Summary
CRITICAL: 6 | HIGH: 4 | MEDIUM: 4 | LOW: 3

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | 6 | F-01, F-02, F-03, F-04, F-05, F-06 |
| HIGH | 4 | F-07, F-08, F-09, F-10 |
| MEDIUM | 4 | F-11, F-12, F-13, F-14 |
| LOW | 3 | F-15, F-16, F-17 |

## Findings

### F-01 [CRITICAL] SQL Injection em todas as queries de produtos, usuários e pedidos
- **Anti-pattern:** AP-01 SQL Injection
- **File:** models.py:28,47-50,57-61,68,92,109-111,126-129,140,148-151,155,157-161,163-166,174,188,192,220,224,279-281,289-299
- **Description:** Todas as queries com parâmetros são montadas por concatenação de strings com dados do request, ex.: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` (login, linha 110) e `" AND (nome LIKE '%" + termo + "%' ..."` (busca, linha 291). Em `criar_pedido`, `item["produto_id"]` e `item["quantidade"]` vêm do JSON sem conversão de tipo e são concatenados (linhas 140, 159-160, 164-165).
- **Impact:** Bypass de login com `' OR '1'='1' --`, leitura de senhas de todos os usuários via `UNION` na busca pública, alteração/remoção arbitrária de dados.
- **Recommendation:** Substituir toda concatenação por placeholders `?` com valores em tupla; montar filtros dinâmicos com lista de cláusulas + lista de parâmetros (Playbook P-01).

### F-02 [CRITICAL] Execução de SQL arbitrário e reset do banco sem autenticação
- **Anti-pattern:** AP-06 Endpoint perigoso sem autenticação
- **File:** app.py:47-57; app.py:59-78
- **Description:** `POST /admin/query` executa o SQL recebido no corpo (`cursor.execute(query)` com `query = dados.get("sql", "")`, linhas 62 e 69) e `POST /admin/reset-db` apaga todas as tabelas (`DELETE FROM usuarios`, linhas 51-54). Nenhuma das duas verifica identidade ou perfil.
- **Impact:** Qualquer cliente anônimo lê, altera ou destrói o banco inteiro (incluindo senhas) com uma única requisição.
- **Recommendation:** Remover a execução de SQL arbitrário; proteger `/admin/*` com middleware de autorização baseado em token de configuração (Playbook P-06).

### F-03 [CRITICAL] Senhas e segredos expostos em respostas da API
- **Anti-pattern:** AP-05 Exposição de dados sensíveis
- **File:** models.py:83,99; controllers.py:285-289
- **Description:** Os serializadores de usuário incluem `"senha": row["senha"]` (linhas 83 e 99), expostos por `GET /usuarios` e `GET /usuarios/<id>`. O `GET /health` devolve `"secret_key": "minha-chave-super-secreta-123"`, `"db_path": "loja.db"` e `"debug": True` (linhas 287-289).
- **Impact:** Qualquer cliente obtém a senha em texto de todos os usuários (inclusive o admin) e a chave secreta da aplicação.
- **Recommendation:** Serializar usuário sem campo de senha; remover `secret_key`, `db_path` e `debug` do health check (Playbook P-05).

### F-04 [CRITICAL] Senhas armazenadas e comparadas em texto puro
- **Anti-pattern:** AP-04 Armazenamento inseguro de senha
- **File:** models.py:109-111,126-129; database.py:75-83
- **Description:** `criar_usuario` grava a senha recebida sem hash (`"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" + ... + senha + ...`), o login compara `senha = '" + senha + "'` no SQL, e o seed insere `("Admin", "admin@loja.com", "admin123", "admin")`.
- **Impact:** Qualquer vazamento do banco (trivial via F-01/F-02/F-03) entrega as credenciais reais dos usuários.
- **Recommendation:** Derivar hash com salt (`werkzeug.security.generate_password_hash`/`check_password_hash`, já disponível via Flask) e verificar a senha no controller, não no SQL (Playbook P-04).

### F-05 [CRITICAL] SECRET_KEY hardcoded e debug ligado fixo no código
- **Anti-pattern:** AP-02 Credenciais / segredos hardcoded e debug ligado
- **File:** app.py:7-8,88; controllers.py:288-289; database.py:76-78
- **Description:** `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`, `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)`; a mesma chave é repetida em literal no health check; senhas de seed reais no código.
- **Impact:** A chave está no VCS (permite forjar sessões assinadas); debug com `host=0.0.0.0` expõe o console interativo do Werkzeug (execução remota de código).
- **Recommendation:** Ler `SECRET_KEY`, `DEBUG`, `HOST`, `PORT`, `DB_PATH` do ambiente via módulo de config; sem chave definida, gerar valor aleatório em runtime e avisar no log; debug desligado por padrão (Playbook P-02).

### F-06 [CRITICAL] models.py é um God Module com 4 domínios e regras de negócio
- **Anti-pattern:** AP-03 God Class / God Module
- **File:** models.py:1-314; database.py:7-86
- **Description:** `models.py` concentra acesso a dados de produtos (4-70, 285-314), usuários (72-131), pedidos (133-233, 275-283) e relatórios (235-273), além de regra de negócio (validação de estoque e cálculo de total, 139-146; faixas de desconto, 256-262) e serialização manual. `database.py` acumula conexão global, criação de schema e seed na mesma função `get_db`.
- **Impact:** Qualquer mudança em um domínio exige mexer no mesmo arquivo; impossível testar regra de negócio sem banco; responsabilidade de cada camada é só nominal.
- **Recommendation:** Separar em `models/` por entidade (só persistência parametrizada), `controllers/` por caso de uso e `database.py` com conexão/schema/seed separados (Playbook P-03).

### F-07 [HIGH] Regras de negócio e efeitos colaterais nas camadas erradas
- **Anti-pattern:** AP-07 Regra de negócio na rota / camada de dados
- **File:** models.py:139-146,163-166,256-262; controllers.py:208-210,247-250; app.py:47-78
- **Description:** Validação de estoque, cálculo de total e baixa de estoque estão na camada de dados (`if produto["estoque"] < item["quantidade"]`, `total = total + (produto["preco"] * item["quantidade"])`); a política de desconto (`if faturamento > 10000: desconto = faturamento * 0.1`) está no model; notificações (`print("ENVIANDO EMAIL: ...")`) disparadas direto no handler; o cancelamento anuncia "Devolver estoque" mas não devolve; `app.py` (composition root) define handlers com SQL.
- **Impact:** Regras de domínio não testáveis isoladamente, duplicação futura e comportamento inconsistente (estoque nunca devolvido no cancelamento).
- **Recommendation:** Mover regras para controllers e notificações para um `notification_service`; models só persistem; `app.py` apenas compõe (Playbook P-09).

### F-08 [HIGH] Conexão SQLite global compartilhada entre threads
- **Anti-pattern:** AP-08 Estado global mutável / sem injeção de dependência
- **File:** database.py:4-5,7-11; controllers.py:3,266; app.py:4,49,66
- **Description:** `db_connection = None` global, alterado via `global db_connection` e aberto com `sqlite3.connect(db_path, check_same_thread=False)`; caminho `db_path = "loja.db"` fixo; controllers e rotas importam `get_db` diretamente.
- **Impact:** Uma única conexão compartilhada por todas as requisições concorrentes (cursores e commits intercalados, transações misturadas); impossível trocar o banco em testes.
- **Recommendation:** Conexão por request em `flask.g` com fechamento em `teardown_appcontext`, caminho do banco vindo da config, inicialização no `create_app` (Playbook P-11).

### F-09 [HIGH] Criação de pedido em múltiplas etapas sem transação
- **Anti-pattern:** AP-09 Operação multi-etapa sem transação
- **File:** models.py:133-169
- **Description:** `criar_pedido` executa `INSERT INTO pedidos`, N × `INSERT INTO itens_pedido` e N × `UPDATE produtos SET estoque = estoque - ...` com um único `db.commit()` no final e sem `rollback` em caso de erro; a checagem de estoque (139-146) e a baixa (163-166) são separadas, sem condição atômica.
- **Impact:** Falha no meio deixa pedido sem itens ou estoque parcialmente baixado (e, pela conexão global de F-08, o próximo commit de outra requisição persiste o estado parcial); duas compras simultâneas podem deixar estoque negativo.
- **Recommendation:** Envolver pedido + itens + estoque em transação explícita com rollback; baixar estoque com `UPDATE ... WHERE id = ? AND estoque >= ?` verificando `rowcount` (Playbook P-10).

### F-10 [HIGH] Login sem token e rotas sensíveis sem verificação de identidade
- **Anti-pattern:** AP-10 Autenticação falsa ou ausente
- **File:** controllers.py:167-186; app.py:14-16,18,24,26,28
- **Description:** `login` apenas devolve os dados do usuário (`"mensagem": "Login OK"`) sem emitir credencial; nenhuma rota verifica identidade — inclusive criação/edição/remoção de produtos, listagem de todos os usuários e pedidos, mudança de status de pedido e relatório financeiro.
- **Impact:** Qualquer cliente anônimo executa operações administrativas e lê dados de todos os clientes.
- **Recommendation:** Proteger ao menos as rotas administrativas (`/admin/*`) com middleware de autorização baseado em token de configuração; registrar como decisão de negócio a proteção das demais rotas, para não quebrar o contrato atual (Playbook P-06).

### F-11 [MEDIUM] Queries N+1 na listagem de pedidos e no relatório
- **Anti-pattern:** AP-11 Query N+1
- **File:** models.py:177-200,209-232,139-141,154-156,239-254; controllers.py:269-274
- **Description:** Para cada pedido é feita uma query de itens (`cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " ...)`, linhas 188 e 220) e, para cada item, uma query do nome do produto (linhas 192 e 224); `criar_pedido` consulta o mesmo produto duas vezes por item; o relatório faz um `COUNT(*)` por status em vez de `GROUP BY`.
- **Impact:** `GET /pedidos` executa 1 + P + I queries; degrada linearmente com o volume de pedidos.
- **Recommendation:** Buscar itens com `JOIN produtos` em uma query (`WHERE pedido_id IN (...)`) e agrupar em memória; relatório com `GROUP BY status` (Playbook P-07).

### F-12 [MEDIUM] `except Exception` repetido em todos os handlers, sem handler central
- **Anti-pattern:** AP-12 Tratamento de erro genérico e disperso
- **File:** controllers.py:10-12,21-22,60-62,95-96,108-109,125-126,133-134,143-144,164-165,185-186,218-220,226-227,234-235,254-255,261-262,291-292; app.py:77-78
- **Description:** Cada handler termina com `except Exception as e: return jsonify({"erro": str(e)}), 500`; formatos de erro divergem (`{"erro"}`, `{"erro", "sucesso": False}`, `{"status": "erro", "detalhes"}`); não existe `@app.errorhandler`.
- **Impact:** Mensagens internas (SQL, stack de tipos) vazam ao cliente; corpo de erro inconsistente; ~18 blocos duplicados.
- **Recommendation:** Exceções de domínio (`ValidationError`, `NotFoundError`, `UnauthorizedError`) tratadas em um error handler central que devolve `{"erro": ..., "sucesso": False}` e loga o erro inesperado sem expor detalhes (Playbook P-08).

### F-13 [MEDIUM] Validação de entrada ausente, duplicada e divergente
- **Anti-pattern:** AP-13 Validação de entrada ausente ou duplicada
- **File:** controllers.py:26-54,66-90,118-121,169-171,195-201,239-245
- **Description:** As regras de produto são copiadas entre criar (28-54) e atualizar (72-90), e divergem (atualizar não valida tamanho do nome nem categoria); `preco < 0` com string gera `TypeError` → 500; `request.get_json()` sem tratar `None` em `login` e `atualizar_status_pedido` (`dados.get` em `None` → 500); itens do pedido sem validação de `produto_id`/`quantidade` (quantidade negativa aumenta o estoque); `float(preco_min)` inválido → 500; status atualizado sem checar se o pedido existe.
- **Impact:** Erros de cliente viram 500, dados inválidos persistidos e manipulação de estoque via quantidade negativa.
- **Recommendation:** Validador único por entidade no controller (tipos, obrigatoriedade, faixas) reutilizado em criar/atualizar, lançando `ValidationError` (Playbook P-15).

### F-14 [MEDIUM] Serialização de entidades duplicada
- **Anti-pattern:** AP-15 Lógica / serialização duplicada
- **File:** models.py:12-21,31-40,304-313,79-86,95-102,178-199,211-231
- **Description:** O dict de produto é montado campo a campo 3 vezes; o de usuário 2 vezes; o bloco inteiro de montagem de pedido com itens é copiado entre `get_pedidos_usuario` e `get_todos_pedidos`.
- **Impact:** Alterar um campo exige editar vários lugares (foi assim que a senha vazou em dois serializadores).
- **Recommendation:** Uma função de serialização por entidade (`produto_to_dict`, `usuario_to_dict` sem senha) e uma única função de carga de pedidos parametrizada por filtro (Playbook P-15).

### F-15 [LOW] Magic numbers e listas de domínio literais
- **Anti-pattern:** AP-16 Magic numbers e strings soltas
- **File:** controllers.py:47,49,52,242,285-286; models.py:247,250,253,257-262; app.py:85,88; database.py:5
- **Description:** Limites `2`/`200` do nome, lista de categorias e de status inline, faixas de desconto `10000/0.1`, `5000/0.05`, `1000/0.02`, strings de status repetidas nas queries, porta `5000`, `"versao": "1.0.0"`, `"loja.db"`.
- **Impact:** Regras de negócio escondidas e propensas a divergir entre arquivos.
- **Recommendation:** Constantes nomeadas no módulo de config (`CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `FAIXAS_DESCONTO`, `NOME_MIN/MAX`) (Playbook P-13).

### F-16 [LOW] `print` usado como logging e notificações simuladas
- **Anti-pattern:** AP-17 `print`/`console.log` como logging
- **File:** controllers.py:8,11,57,61,106,161,179,182,208-210,219,248,250; app.py:56,83-86
- **Description:** Eventos e erros registrados com `print("ERRO: " + str(e))`, e-mails de usuários logados (`print("Login falhou: " + email)`), notificações simuladas com `print("ENVIANDO SMS: ...")`.
- **Impact:** Sem nível, sem timestamp, sem possibilidade de desligar/redirecionar; PII em stdout.
- **Recommendation:** Usar o módulo `logging` com logger por módulo; notificações via serviço dedicado (Playbook P-14).

### F-17 [LOW] Imports mortos, shadowing de builtin e código redundante
- **Anti-pattern:** AP-18 Nomes ruins, imports mortos e estilo obsoleto
- **File:** database.py:2; models.py:2; controllers.py:14,56,64,98,136,160,200,268; models.py:63,70,283
- **Description:** `import os` e `import sqlite3` não usados; parâmetro/variável `id` sombreando o builtin; `if not itens or len(itens) == 0` redundante; `cursor.execute("SELECT 1")` sem uso do resultado; funções que sempre `return True`.
- **Impact:** Ruído de leitura e falsa sensação de verificação.
- **Recommendation:** Remover imports e código morto, renomear `id` para `produto_id`/`usuario_id` internamente (Playbook P-16).

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| app.py:88 | `app.run(..., debug=True)` fixo no código (coberto em F-05) | `FLASK_DEBUG`/config via ambiente |

Nenhuma outra API deprecated detectada (`utcnow`, `before_first_request`, `Model.query.get`, `type(x) ==` — sem ocorrências).

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| GET | / | app.py:33 (index) |
| GET | /produtos | controllers.py:5 (listar_produtos) — registrado em app.py:11 |
| GET | /produtos/busca | controllers.py:111 (buscar_produtos) — app.py:12 |
| GET | /produtos/<int:id> | controllers.py:14 (buscar_produto) — app.py:13 |
| POST | /produtos | controllers.py:24 (criar_produto) — app.py:14 |
| PUT | /produtos/<int:id> | controllers.py:64 (atualizar_produto) — app.py:15 |
| DELETE | /produtos/<int:id> | controllers.py:98 (deletar_produto) — app.py:16 |
| GET | /usuarios | controllers.py:128 (listar_usuarios) — app.py:18 |
| GET | /usuarios/<int:id> | controllers.py:136 (buscar_usuario) — app.py:19 |
| POST | /usuarios | controllers.py:146 (criar_usuario) — app.py:20 |
| POST | /login | controllers.py:167 (login) — app.py:21 |
| POST | /pedidos | controllers.py:188 (criar_pedido) — app.py:23 |
| GET | /pedidos | controllers.py:229 (listar_todos_pedidos) — app.py:24 |
| GET | /pedidos/usuario/<int:usuario_id> | controllers.py:222 (listar_pedidos_usuario) — app.py:25 |
| PUT | /pedidos/<int:pedido_id>/status | controllers.py:237 (atualizar_status_pedido) — app.py:26 |
| GET | /relatorios/vendas | controllers.py:257 (relatorio_vendas) — app.py:28 |
| GET | /health | controllers.py:264 (health_check) — app.py:30 |
| POST | /admin/reset-db | app.py:48 (reset_database) |
| POST | /admin/query | app.py:60 (executar_query) |

## Proposed Target Structure
```
code-smells-project/
├── app.py                          # shim: create_app() + app.run() — `python app.py` continua funcionando
├── requirements.txt
├── .env.example
└── src/
    ├── __init__.py
    ├── app.py                      # create_app(): config, banco, blueprints, middlewares
    ├── errors.py                   # ValidationError, NotFoundError, UnauthorizedError
    ├── config/
    │   └── settings.py             # SECRET_KEY/DEBUG/PORT/DB_PATH/ADMIN_TOKEN via env + constantes de domínio
    ├── database.py                 # conexão por request (flask.g), schema, seed com senhas hasheadas
    ├── models/
    │   ├── produto_model.py
    │   ├── usuario_model.py
    │   └── pedido_model.py         # transação pedido+itens+estoque, JOIN sem N+1, contagem por GROUP BY
    ├── controllers/
    │   ├── produto_controller.py
    │   ├── usuario_controller.py   # cadastro/login com hash
    │   ├── pedido_controller.py
    │   ├── relatorio_controller.py # política de desconto
    │   └── health_controller.py
    ├── views/
    │   ├── produto_routes.py
    │   ├── usuario_routes.py
    │   ├── pedido_routes.py
    │   ├── relatorio_routes.py
    │   └── admin_routes.py         # index, health, /admin/* protegidos
    ├── services/
    │   ├── password_service.py     # werkzeug.security
    │   └── notification_service.py # logging das notificações
    └── middlewares/
        ├── error_handler.py
        └── auth.py                 # require_admin (token de config)
```

================================
Total: 17 findings
================================
