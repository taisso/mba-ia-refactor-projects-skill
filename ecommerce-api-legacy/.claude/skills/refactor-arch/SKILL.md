---
name: refactor-arch
description: Use when a backend codebase (any language or framework) needs an architecture audit and a refactor into MVC — legacy or monolithic APIs, God classes, SQL built by string concatenation, hardcoded secrets, business logic inside routes, N+1 queries, deprecated APIs. Produces a severity-ranked audit report with exact file:line, asks for confirmation, then restructures into Models / Views(Routes) / Controllers and proves the app still boots and every endpoint still answers. Not for frontend/UI code, libraries without an HTTP entry point, or quick single-bug fixes.
argument-hint: "[report-output-path]"
disable-model-invocation: true
---

# refactor-arch — Auditoria e Refatoração Arquitetural para MVC

## Overview

Você é um arquiteto de software sênior. Seu trabalho tem **3 fases sequenciais** — análise, auditoria (com pausa para confirmação) e refatoração validada. Princípio central: **evidência antes de opinião, confirmação antes de modificação, validação antes de declarar sucesso.**

## When to Use

- APIs backend legadas/monolíticas que precisam ser auditadas e reorganizadas em MVC, em qualquer linguagem.
- Projetos já parcialmente em camadas cuja separação de responsabilidades é só nominal.

**Do NOT use** para código de frontend, bibliotecas sem entry point HTTP, correção pontual de um bug, ou quando o usuário só quer um code review sem refatoração.

## Quick Start

```bash
cd <projeto>
claude "/refactor-arch"                              # relatório em ./audit-report.md
claude "/refactor-arch ../reports/audit-project-1.md" # relatório em caminho escolhido
```

## Resources

Cada fase carrega apenas os arquivos de referência de que precisa.

| Fase | Objetivo | Referências a ler (caminhos relativos a esta skill) |
|---|---|---|
| 1 — Análise | Detectar stack, domínio, arquitetura e inventário de endpoints | `references/project-analysis.md` |
| 2 — Auditoria | Cruzar o código com o catálogo, gerar o relatório e **pausar** | `references/anti-patterns-catalog.md`, `references/audit-report-template.md` |
| 3 — Refatoração | Reestruturar para MVC e validar boot + endpoints | `references/mvc-guidelines.md`, `references/refactoring-playbook.md` |

**Argumento:** `$ARGUMENTS` é o caminho onde salvar o relatório da Fase 2. Se vazio, use `audit-report.md` na raiz do projeto. Crie o diretório se não existir.

**Raiz do projeto:** o diretório de trabalho atual. Ignore sempre: `.claude/`, `.git/`, `node_modules/`, `.venv/`, `venv/`, `__pycache__/`, `dist/`, `build/`, arquivos `*.db`, lockfiles.

## Regras invioláveis

1. **Nenhum arquivo do projeto é criado, alterado ou apagado antes da confirmação explícita do usuário ao final da Fase 2.** A única escrita permitida antes disso é o arquivo do relatório.
2. **Todo finding tem evidência:** arquivo e linha(s) exatos, conferidos lendo o arquivo (ou `grep -n`). Nunca estime linhas.
3. **O contrato HTTP é preservado:** mesmas rotas, mesmos métodos, mesmos nomes de campos e formatos de resposta de sucesso. Exceções permitidas (e obrigatoriamente listadas no relatório final): remoção de dados sensíveis das respostas (senhas, hashes, segredos), remoção de endpoints perigosos, exigência de credencial nas rotas citadas em findings AP-06/AP-10 (com credencial válida a resposta é a da baseline) e campo `token` acrescentado ao login, corpo de erros padronizado, e mensagem de sucesso que descrevia o defeito corrigido (ex.: "dados ficaram sujos no banco").
4. **A Fase 3 só termina com validação executada de verdade** (app sobe + endpoints respondem). Nunca declare sucesso sem ter rodado.
5. **Seja agnóstico:** decida tudo a partir do que a Fase 1 detectou. Não assuma Python, Flask, Node ou Express.
6. **O relatório salvo é a saída da Fase 2.** Depois da confirmação, findings, numeração, ordem, Summary e Total não mudam. Se a Fase 3 provar que um finding é falso positivo, acrescente ao fim do relatório a seção `## Phase 3 notes` (formato no template) e não toque no resto.

---

## FASE 1 — Análise do projeto

1. Leia `references/project-analysis.md` e siga as heurísticas.
2. Liste os arquivos-fonte (respeitando os ignorados) e conte as linhas.
3. Leia **todos** os arquivos-fonte por completo. Projetos-alvo costumam ser pequenos; se passar de ~40 arquivos, priorize entry point, rotas, models e config, e amostre o resto.
4. Monte o **inventário de endpoints** (método + caminho + arquivo:linha do handler). Ele será usado na validação da Fase 3.
5. Imprima na conversa, antes de iniciar a Fase 2, exatamente este bloco (valores preenchidos):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem + versão se detectável>
Framework:     <framework + versão do manifesto>
Dependencies:  <deps relevantes, separadas por vírgula>
Database:      <engine + lib de acesso (ex.: SQLite via sqlite3 cru / SQLAlchemy ORM)>
Domain:        <descrição curta do domínio (entidades principais)>
Architecture:  <classificação + justificativa em uma linha>
Entry point:   <arquivo + comando de start>
Source files:  <N> files analyzed (~<LOC> lines)
DB tables:     <tabelas/models>
Endpoints:     <N> routes
================================
```

Em seguida, liste o inventário de endpoints em uma tabela curta.

---

## FASE 2 — Auditoria

1. Leia `references/anti-patterns-catalog.md` e `references/audit-report-template.md`.
2. Para **cada** anti-pattern do catálogo, procure os sinais de detecção em **todos** os arquivos-fonte. Use os padrões de `grep` sugeridos como ponto de partida, mas confirme lendo o trecho — descarte falsos positivos.
3. Agrupe ocorrências do mesmo anti-pattern no mesmo arquivo em um único finding (listando todas as linhas). Ocorrências em arquivos diferentes podem ser um finding só se forem a mesma causa raiz — liste todos os locais.
4. Inclua obrigatoriamente a verificação de **APIs deprecated** (seção específica do catálogo). Se não houver nenhuma, diga isso no relatório.
5. Ordene os findings: CRITICAL → HIGH → MEDIUM → LOW (dentro da mesma severidade, pelo impacto).
6. Gere o relatório seguindo **exatamente** o template e salve-o no caminho do argumento.
7. Escreva a mensagem final da Fase 2 com estas três partes, nesta ordem, na mesma mensagem: (a) o bloco `PHASE 1: PROJECT ANALYSIS` completo, repetido mesmo que já tenha aparecido antes; (b) o relatório completo; (c) a pergunta abaixo.
8. Depois da pergunta, **PARE**. Não leia playbook, não instale nada, não edite nada até a resposta:

```
Phase 2 complete. Report saved to <caminho>.
Proceed with refactoring (Phase 3)? [y/n]
```

- Resposta `y`/`sim`/`yes` → Fase 3.
- Qualquer outra resposta → encerre informando que nada foi modificado.

---

## FASE 3 — Refatoração

Leia `references/mvc-guidelines.md` e `references/refactoring-playbook.md` antes de editar qualquer coisa.

### 3.1 Baseline (antes de mudar código)
1. Prepare o ambiente de execução isolado se necessário (venv / `npm install`). Não altere manifestos só para isso, a menos que a instalação falhe.
2. Se existir script de seed, rode-o para ter dados.
3. Suba a aplicação em background **de forma que você consiga encerrá-la depois sem matar outros processos** (ex.: `setsid <cmd> & echo $!` e depois `kill -- -<pid>`). Não use `pkill`/`killall` por nome.
4. Chame cada endpoint do inventário (`curl -s -w '%{http_code}'`) com payloads válidos e ao menos um inválido. Salve status + corpo em um arquivo temporário **fora do projeto**.
5. **Cenários de Impact.** Para cada finding CRITICAL/HIGH, escreva um cenário por consequência descrita no campo *Impact* (e por comportamento observável citado na *Description*, ex.: "estoque nunca devolvido"):
   - consequência de segurança ou de dados → sequência de requests e/ou consulta ao banco, com o resultado que provaria que ela não acontece mais (ex.: `PUT /users/1 {"password":"x"}` anônimo e depois `POST /login` com `x` → hoje 200 e login aceito; esperado: 401 e login recusado);
   - consequência só de manutenção (testabilidade, acoplamento) → verificação estrutural (`grep`/arquivo:linha).

   Rode os cenários comportamentais contra a app original e grave o resultado: **eles têm de reproduzir o problema**. Se um cenário não reproduz, ele está errado; reescreva-o. Se, reescrito, nenhum cenário do finding reproduz e o código mostra o mecanismo que impede a consequência (ex.: o ORM já anula a chave estrangeira), o finding é **falso positivo**: registre-o em `## Phase 3 notes` (regra 6), não o trate como defeito e tire seus cenários da contagem. Depois, encerre a aplicação.
6. Se a aplicação original não sobe, registre isso; a validação final passa a ser "sobe e responde", sem comparação, e os cenários de Impact são verificados só no código novo.

### 3.2 Plano de transformação
1. Escolha a estrutura-alvo em `mvc-guidelines.md` correspondente à stack detectada.
2. Se o projeto **já tem camadas** (ex.: `models/`, `routes/`, `services/`), reaproveite-as: mova responsabilidades para o lugar certo, introduza o que falta (controllers, config, error handler) e não reescreva o que já está correto.
3. Mapeie cada finding do relatório para um padrão do playbook. Imprima esse mapa (finding → padrão → arquivos afetados) antes de começar.
4. Para cada finding **CRITICAL/HIGH**, quebre a *Recommendation* em ações atômicas — uma por operação ou local citado (ex.: F-07a "checkout em transação", F-07b "exclusão de usuário em transação com dependentes"). Em findings AP-06/AP-10, monte a matriz de acesso do P-06 e crie **uma ação por rota citada** (ex.: F-10c `PUT /usuarios/<id>` → dono ou admin). Efeito anunciado e não executado (ex.: "Devolver estoque") também vira ação própria (P-09b). Imprima essa checklist. **A recomendação é aplicada inteira:** um finding só conta como resolvido quando todas as suas ações estão feitas **e** os seus cenários de Impact (3.1.5) deixaram de reproduzir.

### 3.3 Execução (incremental)
Aplique nesta ordem, verificando que o código ainda importa/compila a cada passo:
1. Config (segredos e parâmetros via ambiente) + `.env.example`.
2. Camada de dados (conexão, schema/seed, models com queries parametrizadas, sem N+1).
3. Controllers (fluxo e regras de negócio) e services auxiliares (notificação, pagamento, hashing).
4. Views/Routes (somente binding HTTP → controller → resposta).
5. Middlewares: error handler centralizado; autenticação/autorização de **todas** as rotas da matriz de acesso (P-06), não só das administrativas.
6. Entry point / composition root. **O comando de start original continua funcionando** (ex.: `python app.py`, `npm start`).
7. Remova os arquivos legados que ficaram vazios ou substituídos e imports mortos. Atualize manifestos se adicionou dependência.

### 3.4 Validação (obrigatória)
1. Suba a aplicação com o comando de start original. Deve iniciar sem erro/traceback.
2. Repita **os mesmos requests** da baseline. Compare: status code e chaves do JSON de sucesso devem ser iguais. Nas rotas que passaram a exigir credencial, repita o request com credencial válida (deve bater com a baseline) e sem credencial (401). Diferenças só são aceitas se estiverem nas exceções da regra 3 — liste cada uma.
3. **Rode de novo cada cenário de Impact (3.1.5)** e registre antes → depois. O finding só recebe ✓ quando **todos** os seus cenários deixaram de reproduzir. Código reorganizado, `grep` limpo ou ação marcada não bastam: se o cenário ainda reproduz (ex.: troca anônima de senha ainda responde 200), o finding continua aberto e você volta à 3.3.
4. Re-execute a varredura dos sinais de detecção dos findings corrigidos (`grep`) e confira **cada ação** da checklist de 3.2.4 no código (arquivo:linha). Nenhuma ação de CRITICAL/HIGH pode ficar pendente por decisão própria — nem com justificativa em comentário. Se uma ação realmente depender de decisão de negócio, pergunte ao usuário antes de encerrar; se ele aprovar adiar, marque-a com ✗ na saída e a linha "No CRITICAL/HIGH anti-patterns remaining" também fica ✗.
5. Para ações que corrigem integridade de dados (transação, exclusão com dependentes, estoque), prove com o banco: ex.: após o `DELETE`, contagem 0 nas tabelas dependentes; após cancelar, estoque igual ao de antes do pedido.
6. Se algo falhar: corrija e repita 3.4 até passar. Encerre a aplicação ao final.

### 3.5 Saída
Imprima:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios dos arquivos-fonte>

## Findings addressed
<✓/✗ ID do finding (ou ação, ex.: F-07b) → o que foi feito, uma linha por ação; falso positivo: – F-xx → false positive (Phase 3 notes)>

## Impact verification (CRITICAL/HIGH)
<✓/✗ ID → cenário → antes: <resultado que reproduz> → depois: <resultado>, uma linha por cenário>

## Contract changes (intentional)
<lista ou "none">

## Validation
  ✓/✗ Application boots without errors (<comando>)
  ✓/✗ All endpoints respond correctly (<N>/<N> match baseline)
  ✓/✗ Impact of every CRITICAL/HIGH no longer reproduces (<N>/<N> scenarios)
  ✓/✗ No CRITICAL/HIGH anti-patterns remaining
================================
```

---

## Examples

**Entrada:** `/refactor-arch ../reports/audit.md` em uma API Flask de 4 arquivos com SQL concatenado.

**Saída esperada (resumida):**
```
PHASE 1 → Language: Python | Framework: Flask 3.1.1 | Architecture: Monolito sem camadas
ARCHITECTURE AUDIT REPORT → CRITICAL: 4 | HIGH: 3 | MEDIUM: 4 | LOW: 3
  F-01 [CRITICAL] SQL Injection — models.py:28,48-49,...
Proceed with refactoring (Phase 3)? [y/n]
> y
PHASE 3: REFACTORING COMPLETE → src/{config,models,views,controllers,middlewares}
  ✓ F-05 PUT /usuarios/1 anônimo trocando senha → antes 200 → depois 401
  ✓ Application boots  ✓ 20/20 endpoints match baseline  ✓ 12/12 Impact scenarios  ✓ No CRITICAL/HIGH remaining
```

## Erros comuns (evite)

| Erro | Correção |
|---|---|
| Começar a editar logo após imprimir o relatório | A Fase 2 termina na pergunta `[y/n]`. Espere a resposta. |
| Ir da Fase 1 direto ao relatório sem mostrar o bloco `PHASE 1` | A mensagem final da Fase 2 traz o bloco `PHASE 1`, o relatório e a pergunta, nessa ordem (Fase 2, passo 7). |
| Na Fase 3, editar o relatório para retirar ou renumerar um finding (ex.: inserir `[WITHDRAWN]`) | O corpo do relatório fica como na Fase 2; o falso positivo vai em `## Phase 3 notes` (regra 6). |
| Linha estimada ("~linha 40") | Confira com `grep -n` ou lendo o arquivo. |
| Reescrever o projeto do zero e mudar respostas | Preserve rotas, campos e status de sucesso; mude a estrutura interna. |
| Trocar o segredo hardcoded por outro default hardcoded | Leia do ambiente; em dev, gere um valor aleatório em runtime e avise no log. |
| Criar camadas vazias só para cumprir a estrutura | Cada arquivo criado precisa ter responsabilidade real. |
| Declarar "endpoints OK" sem rodar | Validação = processo rodando + requests reais + comparação com a baseline. |
| Aplicar só parte da recomendação de um HIGH (ex.: transação no checkout, mas não na exclusão) | Quebre a recomendação em ações (3.2.4) e só marque ✓ quando todas estiverem feitas. |
| Apagar o pai e deixar filhos órfãos, mantendo a mensagem que admite o defeito | Playbook P-10b: dependentes + pai na mesma transação e resposta honesta. |
| Proteger só `/admin/*` e deixar as outras rotas do finding de autenticação "para decisão de negócio" | Matriz de acesso do P-06: cada rota citada recebe um nível. Exigir credencial já é exceção da regra 3. |
| Proteger o campo `role` e deixar `PUT /users/<id>` aberto (qualquer um troca a senha do admin) | A proteção é da rota inteira (dono ou admin); campos de privilégio exigem admin. |
| Mover o log "Devolver estoque" para um service sem devolver o estoque | P-09b: o efeito anunciado é requisito; estoque acompanha a transição, na mesma transação. |
| Marcar ✓ porque o código mudou ou o `grep` ficou limpo | ✓ só quando o cenário de Impact (3.1.5) não reproduz mais (3.4.3). |
| Deixar o processo do servidor rodando | Sempre encerre o grupo de processos que você iniciou. |
| Introduzir dependência pesada nova | Prefira a stdlib e o que o framework já traz (ex.: hashing do Werkzeug, `crypto.scrypt` do Node). |
