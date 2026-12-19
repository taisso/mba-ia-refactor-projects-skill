# Criação de Skills — Refatoração Arquitetural Automatizada

Ao longo do curso você aprendeu o que são Skills e como elas permitem que um agente de IA atue como um especialista em tarefas específicas. Agora imagine o seguinte cenário: você herdou 3 projetos legados com problemas de arquitetura, segurança e qualidade de código. Revisar e corrigir tudo manualmente levaria dias.

Neste desafio, você vai criar uma Skill que automatiza esse processo — analisando, auditando e refatorando qualquer projeto para o padrão MVC, independente da tecnologia.

## Objetivo

Você deve entregar uma Skill capaz de:

- Analisar uma codebase detectando linguagem, framework e arquitetura atual
- Identificar anti-patterns e code smells, classificando por severidade com arquivo e linha exatos
- Gerar um relatório de auditoria estruturado com todos os achados
- Refatorar o projeto para o padrão MVC (Model-View-Controller), eliminando os problemas encontrados
- Validar o resultado garantindo que a aplicação continua funcionando após as mudanças

A skill deve ser agnóstica de tecnologia, funcionando com diferentes linguagens e frameworks.

## Contexto

### Definição de Severidades

Para padronizar a sua auditoria e os relatórios gerados pela IA, utilize a seguinte escala de classificação baseada em problemas de MVC e SOLID:

- **CRITICAL:** Falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis (ex: credenciais hardcoded, SQL Injection) ou violam completamente a separação de responsabilidades (ex: "God Class" contendo banco de dados, lógicas complexas e roteamento no mesmo arquivo).
- **HIGH:** Fortes violações do padrão MVC ou princípios SOLID que dificultam muito a manutenção e testes (ex: lógicas de negócio pesadas presas dentro de Controllers, forte acoplamento sem Injeção de Dependência, ou uso de estado global mutável em toda a aplicação).
- **MEDIUM:** Problemas de padronização, duplicação de código ou gargalos de performance moderada (ex: Queries N+1 no banco de dados, uso inadequado de middlewares, validações ausentes nas rotas).
- **LOW:** Melhorias de legibilidade, nomenclatura de variáveis ruins, ou "magic numbers" soltos pelo código.

### Exemplo de Uso no CLI

```bash
# Executar a skill no projeto com problemas
cd code-smells-project
claude "/refactor-arch"
```

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:      Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolítica — tudo em 4 arquivos, sem separação de camadas
Source files:  4 files analyzed
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================
```

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~800 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class / God Method
File: models.py:1-350
Description: Arquivo único contém toda lógica de negócio, queries SQL, validação e formatação para 4 domínios diferentes.
Impact: Impossível testar em isolamento, qualquer mudança afeta tudo.
Recommendation: Separar em models e controllers por domínio.

### [CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'
...

================================
Total: 14 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
> y
```

```
[... refatoração executada ...]

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── config/settings.py
├── models/
│   ├── produto_model.py
│   └── usuario_model.py
├── views/
│   └── routes.py
├── controllers/
│   ├── produto_controller.py
│   └── pedido_controller.py
├── middlewares/error_handler.py
└── app.py (composition root)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
```

## Tecnologias obrigatórias

- **Ferramenta:** uma das três opções abaixo (não são aceitas outras ferramentas):
  - Claude Code
  - Gemini CLI
  - OpenAI Codex
- **Recurso:** Custom Skills (ou o equivalente na ferramenta escolhida)
- **Formato dos arquivos de referência:** Markdown
- **Projetos-alvo:** Python/Flask (2 projetos) e Node.js/Express (1 projeto) (fornecidos no repositório base)

> **Nota sobre a ferramenta:** Os exemplos deste documento usam o Claude Code (`.claude/skills/`) como referência, pois é a ferramenta utilizada no curso. Se você optar por Gemini CLI ou Codex, adapte o nome da pasta e o comando de invocação conforme a convenção dela — o conceito de skill e a estrutura interna (SKILL.md + arquivos de referência) permanecem os mesmos.

## Requisitos

### 1. Análise Manual dos Projetos

Antes de criar a skill, você deve entender os problemas que ela vai resolver.

**Tarefas:**

- Analisar o projeto `code-smells-project/` (Python/Flask — API de E-commerce)
- Analisar o projeto `ecommerce-api-legacy/` (Node.js/Express — LMS API com fluxo de checkout)
- Analisar o projeto `task-manager-api/` (Python/Flask — API de Task Manager)

Para cada projeto, identificar e documentar no mínimo 5 problemas, incluindo pelo menos:

- 1 de severidade CRITICAL ou HIGH
- 2 de severidade MEDIUM
- 2 de severidade LOW

Documentar os achados na seção "Análise Manual" do seu `README.md`

> **Dica:** Não precisa encontrar todos os problemas — foque nos que têm maior impacto arquitetural. Use os projetos como insumo para entender quais padrões sua skill precisa detectar.

> **Por que 3 projetos?** Dois são Python/Flask (com níveis de organização diferentes) e um é Node.js/Express. Sua skill precisa funcionar nos 3 para provar que é verdadeiramente agnóstica de tecnologia — lidando tanto com código completamente desestruturado quanto com projetos que já possuem alguma separação de camadas.

### 2. Criação da Skill

Agora que você conhece os problemas, crie uma skill que os detecte, gere um relatório de auditoria e corrija automaticamente.

**Tarefas:**

Criar a skill dentro do projeto `code-smells-project/` e implementar o SKILL.md com 3 fases sequenciais:

- **Fase 1 — Análise:** Detectar stack, mapear arquitetura atual, imprimir resumo
- **Fase 2 — Auditoria:** Cruzar código contra catálogo de anti-patterns, gerar relatório, pedir confirmação
- **Fase 3 — Refatoração:** Reestruturar para o padrão MVC, validar que funciona

Criar arquivos de referência em Markdown que forneçam à skill o conhecimento necessário para executar as 3 fases. Os arquivos devem cobrir **obrigatoriamente** as seguintes áreas de conhecimento:

| Área de conhecimento | O que deve conter |
|---|---|
| Análise de projeto | Heurísticas para detecção de linguagem, framework, banco de dados e mapeamento de arquitetura |
| Catálogo de anti-patterns | Anti-patterns com sinais de detecção e classificação de severidade |
| Template de relatório | Formato padronizado do relatório de auditoria (Fase 2) |
| Guidelines de arquitetura | Regras do padrão MVC alvo (camadas Models, Views/Routes e Controllers, responsabilidades de cada uma) |
| Playbook de refatoração | Padrões concretos de transformação para cada anti-pattern (com exemplos de código) |

> **Nota:** Você tem liberdade para organizar os arquivos de referência como preferir — pode usar os nomes e a quantidade de arquivos que fizer sentido para sua skill. O importante é que todas as 5 áreas de conhecimento estejam cobertas. O nome da skill (`refactor-arch`) e o arquivo `SKILL.md` são obrigatórios e não devem ser alterados. O path da skill segue a convenção da ferramenta escolhida (no Claude Code, por exemplo, é `.claude/skills/refactor-arch/`).

**Requisitos da skill:**

- Deve ser agnóstica de tecnologia — deve funcionar corretamente nos 3 projetos fornecidos, independente da stack ou nível de organização
- O catálogo de anti-patterns deve conter no mínimo 8 anti-patterns com severidade distribuída (CRITICAL, HIGH, MEDIUM, LOW)
- O catálogo deve incluir detecção de APIs deprecated — identificar uso de APIs obsoletas e recomendar o equivalente moderno
- O playbook deve ter no mínimo 8 padrões de transformação com exemplos de código antes/depois
- A Fase 2 deve pausar e pedir confirmação antes de modificar qualquer arquivo
- A Fase 3 deve validar o resultado (boot da aplicação + endpoints funcionando)

### 3. Execução da Skill

Execute sua skill nos 3 projetos e valide que ela funciona em todas as stacks.

#### Projeto 1 — code-smells-project (Python/Flask)

Invocar a skill no Claude Code:

```bash
claude "/refactor-arch"
```

> **Nota:** O comando acima é o exemplo com Claude Code. Se você estiver usando Gemini CLI ou Codex, utilize o comando equivalente para invocar uma skill na sua ferramenta.

- Verificar que a Fase 1 detecta corretamente a stack e imprime o resumo
- Verificar que a Fase 2 encontra no mínimo 5 dos problemas documentados na sua análise manual
- Confirmar a execução da Fase 3
- Verificar que a Fase 3:
  - Cria a estrutura de diretórios baseada em MVC
  - A aplicação inicia sem erros
  - Os endpoints originais continuam respondendo
- Salvar o relatório de auditoria (output da Fase 2) em `reports/audit-project-1.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

Prove que sua skill é reutilizável em outro projeto de backend, mas com stack diferente.

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `ecommerce-api-legacy/`
- Invocar a skill:

```bash
cd ../ecommerce-api-legacy
claude "/refactor-arch"
```

- Verificar que as 3 fases executam corretamente neste projeto
- Salvar o relatório em `reports/audit-project-2.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 3 — task-manager-api (Python/Flask)

Agora o teste com um projeto Python/Flask que já possui alguma organização de camadas (models, routes, services, utils).

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `task-manager-api/`
- Invocar a skill:

```bash
cd ../task-manager-api
claude "/refactor-arch"
```

- Verificar que:
  - A Fase 1 detecta corretamente Python/Flask como stack e identifica o domínio de Task Manager
  - A Fase 2 identifica problemas mesmo em um projeto parcialmente organizado
  - A Fase 3 melhora a estrutura sem quebrar a aplicação (todos os endpoints devem continuar respondendo)
- Salvar o relatório em `reports/audit-project-3.md`
- Commitar o código refatorado do projeto no repositório

> **Nota:** Este projeto já possui alguma separação de camadas, mas isso não significa que a arquitetura está adequada. A skill deve identificar tanto problemas de código (segurança, performance, qualidade) quanto oportunidades de melhoria arquitetural. Se houver mudanças estruturais necessárias, a skill deve propô-las e executá-las.

#### Validação

Para cada projeto refatorado, valide o seguinte checklist:

```markdown
## Checklist de Validação

### Fase 1 — Análise
- [ ] Linguagem detectada corretamente
- [ ] Framework detectado corretamente
- [ ] Domínio da aplicação descrito corretamente
- [ ] Número de arquivos analisados condiz com a realidade

### Fase 2 — Auditoria
- [ ] Relatório segue o template definido nos arquivos de referência
- [ ] Cada finding tem arquivo e linhas exatos
- [ ] Findings ordenados por severidade (CRITICAL → LOW)
- [ ] Mínimo de 5 findings identificados
- [ ] Detecção de APIs deprecated incluída (se aplicável)
- [ ] Skill pausa e pede confirmação antes da Fase 3

### Fase 3 — Refatoração
- [ ] Estrutura de diretórios segue padrão MVC
- [ ] Configuração extraída para módulo de config (sem hardcoded)
- [ ] Models criados para abstrair dados
- [ ] Views/Routes separadas para visualização ou roteamento
- [ ] Controllers concentram o fluxo da aplicação
- [ ] Error handling centralizado
- [ ] Entry point claro
- [ ] Aplicação inicia sem erros
- [ ] Endpoints originais respondem corretamente
```

> **Dica:** Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Entregável

Repositório público no GitHub (fork do repositório base) contendo:

- Skill completa em `.claude/skills/refactor-arch/` (dentro dos 3 projetos)
- Código refatorado dos 3 projetos (resultado da execução da Fase 3, commitado no repositório)
- Relatórios de auditoria em `reports/` (3 arquivos)
- `README.md` atualizado

### Estrutura do repositório

Faça um fork do repositório base contendo os três projetos com code smells.

> **Nota:** A estrutura abaixo usa Claude Code como exemplo (`.claude/skills/`). Se estiver usando outra ferramenta, adapte os caminhos conforme a convenção dela.

```
desafio-skills/
├── README.md                              # Sua documentação
│
├── code-smells-project/                   # Projeto 1 — Python/Flask (API de E-commerce)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← SUA SKILL AQUI
│   │           ├── SKILL.md
│   │           └── (arquivos de referência)
│   ├── app.py
│   ├── controllers.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
│
├── ecommerce-api-legacy/                  # Projeto 2 — Node.js/Express (LMS API com checkout)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── src/
│   │   ├── app.js
│   │   ├── AppManager.js
│   │   └── utils.js
│   ├── api.http
│   └── package.json
│
├── task-manager-api/                      # Projeto 3 — Python/Flask (API de Task Manager)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── app.py
│   ├── database.py
│   ├── seed.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── utils/
│
└── reports/                               # Relatórios gerados
    ├── audit-project-1.md                 # Saída da Fase 2 no projeto 1
    ├── audit-project-2.md                 # Saída da Fase 2 no projeto 2
    └── audit-project-3.md                 # Saída da Fase 2 no projeto 3
```

**O que você vai criar:**

- `.claude/skills/refactor-arch/` — A skill completa (SKILL.md + arquivos de referência)
- Código refatorado dos 3 projetos — resultado da execução da Fase 3, commitado no repositório
- `reports/audit-project-{1,2,3}.md` — Relatório de auditoria de cada projeto
- `README.md` — Documentação do seu processo

**O que já vem pronto:**

- `code-smells-project/` — API de E-commerce Python/Flask com code smells intencionais
- `ecommerce-api-legacy/` — LMS API Node.js/Express (com fluxo de checkout) e problemas de implementação
- `task-manager-api/` — API de Task Manager Python/Flask com organização parcial e problemas de segurança/qualidade

> **Dica:** Cada projeto contém problemas intencionais de diferentes severidades (CRITICAL, HIGH, MEDIUM, LOW), incluindo falhas de segurança, violações arquiteturais e problemas de qualidade de código. Parte do desafio é identificá-los por conta própria através da análise manual do código.

### README.md deve conter

**A) Seção "Análise Manual":**

- Lista dos problemas identificados manualmente em cada projeto
- Classificação por severidade
- Justificativa de por que cada problema é relevante

**B) Seção "Construção da Skill":**

- Decisões de design: como estruturou o SKILL.md e os arquivos de referência
- Quais anti-patterns incluiu no catálogo e por quê
- Como garantiu que a skill é agnóstica de tecnologia
- Desafios encontrados e como resolveu

**C) Seção "Resultados":**

- Resumo dos relatórios de auditoria dos 3 projetos (quantos findings por severidade em cada)
- Comparação antes/depois da estrutura de cada projeto
- Checklist de validação preenchido para cada projeto
- Screenshots ou logs mostrando as aplicações rodando após refatoração
- Observações sobre como a skill se comportou em stacks diferentes

**D) Seção "Como Executar":**

- Pré-requisitos (a ferramenta escolhida — Claude Code, Gemini CLI ou Codex — instalada e configurada)
- Comandos para executar a skill em cada projeto
- Como validar que a refatoração funcionou

### Ordem de execução sugerida

**1. Analisar os projetos manualmente**

Leia o código dos três projetos e documente os problemas encontrados.

**2. Criar a skill**

Escreva o SKILL.md e os arquivos de referência.

**3. Executar nos 3 projetos**

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Salve a saída da Fase 2 de cada projeto em `reports/audit-project-{1,2,3}.md`.

**4. Iterar**

Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Critérios de Aceite

A skill deve atingir os seguintes mínimos em **todos os 3 projetos**:

| Critério | Requisito |
|---|---|
| Fase 1 detecta stack corretamente | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 encontra >= 5 findings | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 inclui pelo menos 1 CRITICAL ou HIGH | OBRIGATÓRIO (3/3 projetos) |
| Fase 3 aplicação funciona após refatoração | OBRIGATÓRIO (3/3 projetos) |

**IMPORTANTE:** Todos os critérios devem ser atingidos nos 3 projetos, não apenas em um!

> **Sobre o projeto 3 (task-manager-api):** Este projeto já possui alguma organização. "aplicação funciona" significa que a API inicia sem erros e todos os endpoints continuam respondendo corretamente.

## Referências

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills) — Documentação oficial sobre como criar e estruturar Skills
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview) — Visão geral do Claude Code e suas capacidades
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Guia completo da Anthropic sobre construção de Skills
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills) — Blog oficial da Anthropic sobre Agent Skills

---

## Dicas Finais

- **Comece pela análise manual** — entender os problemas profundamente é essencial para criar uma skill que os detecte.
- **O SKILL.md é um prompt** — ele instrui o agente sobre o que fazer, enquanto os arquivos de referência fornecem o conhecimento de domínio.
- **Seja específico nos sinais de detecção** — "código ruim" não ajuda; "query SQL dentro de loop for" é acionável.
- **Teste incrementalmente** — não tente criar a skill perfeita de primeira.
- **A skill deve ser copiável** — se ela só funciona em um projeto específico, está acoplada demais. Teste nos 3 projetos para validar.
- **Projetos diferentes exigem adaptação** — a Fase 3 de um projeto já parcialmente organizado não vai ter as mesmas transformações de um monolito. Sua skill deve se adaptar ao contexto.
- **Pedir confirmação na Fase 2 é obrigatório** — o humano deve revisar o relatório antes de qualquer modificação.
- **Consulte as referências do curso** — revise a documentação oficial da ferramenta escolhida e os materiais das aulas para relembrar a estrutura e anatomia de uma skill.
---

# Documentação da Entrega

## A) Análise Manual

Análise feita lendo o código dos três projetos antes de criar a skill. A severidade segue a escala definida acima (CRITICAL → LOW). As respostas dos endpoints **antes** da refatoração estão registradas em `reports/evidence/baseline-project-{1,2,3}.txt`.

### Projeto 1 — `code-smells-project` (Python/Flask, API de E-commerce)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection — queries montadas por concatenação de strings (inclusive no login) | `models.py:28,48,58,92,110,127,174,280,291` | Qualquer campo de entrada permite ler/alterar/apagar o banco; o login pode ser burlado com `' OR '1'='1`. |
| 2 | CRITICAL | Endpoint que executa SQL arbitrário e reset do banco sem autenticação | `app.py:47-78` | Qualquer cliente HTTP pode apagar ou exfiltrar todos os dados. |
| 3 | CRITICAL | `SECRET_KEY` hardcoded, `DEBUG=True` e o segredo **devolvido** pelo `/health` | `app.py:7-8,88`, `controllers.py:284-289` | Segredo versionado e exposto publicamente; debug em produção expõe o console do Werkzeug. |
| 4 | CRITICAL | Senhas em texto plano no banco e retornadas em `GET /usuarios` | `database.py:76-78`, `models.py:83,99` | Vazamento direto de credenciais de todos os usuários. |
| 5 | HIGH | Sem separação de camadas — `models.py` mistura acesso a dados, regra de negócio e serialização de 4 domínios | `models.py:1-314` | Impossível testar isoladamente; qualquer mudança afeta todos os domínios. |
| 6 | HIGH | Conexão global mutável compartilhada entre threads (`check_same_thread=False`) | `database.py:4-10` | Estado global, acoplamento e risco de concorrência. |
| 7 | HIGH | Regra de negócio (faixas de desconto) dentro da camada de dados | `models.py:256-262` | Regra de domínio escondida em query helper, sem reuso nem teste. |
| 8 | MEDIUM | Queries N+1 ao listar pedidos (1 query por pedido + 1 por item) | `models.py:171-233` | Degrada linearmente com o volume de pedidos. |
| 9 | MEDIUM | Validação de produto duplicada em criar/atualizar | `controllers.py:24-96` | Regras divergem com o tempo (atualizar não valida categoria nem tamanho do nome). |
| 10 | MEDIUM | `except Exception` em todo controller devolvendo `str(e)` ao cliente; sem handler central | `controllers.py` (todas as funções) | Vaza detalhes internos e repete tratamento de erro em ~20 lugares. |
| 11 | MEDIUM | Criação de pedido sem transação atômica (estoque e itens atualizados em passos soltos) | `models.py:133-169` | Falha no meio deixa pedido inconsistente. |
| 12 | LOW | `print` como logging e notificações simuladas com `print` | `controllers.py:8,57,208-210,248-250` | Sem níveis, sem destino configurável; notificação acoplada ao controller. |
| 13 | LOW | Magic numbers e listas soltas (faixas 10000/5000/1000, 0.1/0.05/0.02, categorias e status válidos) | `models.py:257-262`, `controllers.py:52,242` | Regras implícitas e espalhadas, difíceis de alterar. |
| 14 | LOW | Serialização de linha repetida manualmente em cada função | `models.py:12-21,31-40,304-313` | Duplicação e código verboso. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | God Class — `AppManager` cria o banco, o schema, o seed, registra rotas e contém toda a regra de negócio | `src/AppManager.js:1-141` | Violação total de separação de responsabilidades; nada é testável isoladamente. |
| 2 | CRITICAL | Credenciais de banco e chave de pagamento `pk_live` hardcoded | `src/utils.js:1-7` | Segredos de produção versionados no repositório. |
| 3 | CRITICAL | Número do cartão e chave do gateway impressos no log | `src/AppManager.js:45` | Violação de PCI-DSS; dados sensíveis em logs (confirmado no boot da baseline). |
| 4 | CRITICAL | "Hash" de senha caseiro baseado em base64 (reversível, sem salt) | `src/utils.js:17-23`, `src/AppManager.js:68` | Senhas recuperáveis em caso de vazamento. |
| 5 | HIGH | Estado global mutável exportado (`globalCache`, `totalRevenue`) | `src/utils.js:9-10,25` | Estado compartilhado implícito; `totalRevenue` é exportado por valor e nunca atualizado. |
| 6 | HIGH | Checkout com callbacks aninhados e sem transação (matrícula pode ficar sem pagamento) | `src/AppManager.js:37-77` | Callback hell; falha parcial deixa dados inconsistentes. |
| 7 | HIGH | Rotas administrativas e de exclusão sem autenticação; delete deixa matrículas/pagamentos órfãos | `src/AppManager.js:80,131-136` | Qualquer um apaga usuários e vê o faturamento. |
| 8 | MEDIUM | N+1 dentro de `forEach` aninhado no relatório financeiro | `src/AppManager.js:89-127` | 2 queries por matrícula; contador manual de pendências é frágil. |
| 9 | MEDIUM | Validação mínima de entrada e erros respondidos como texto solto (sem JSON nem handler central) | `src/AppManager.js:35,38,41,51,55` | Contrato de erro inconsistente para os clientes. |
| 10 | MEDIUM | API deprecated/legada — callbacks do `sqlite3` em vez de `async/await` | `src/AppManager.js:37-136` | Padrão obsoleto que impede try/catch e transações legíveis. |
| 11 | LOW | Nomes crípticos (`u`, `e`, `p`, `cid`, `cc`, `usr`, `eml`, `c_id`) | `src/AppManager.js:29-33` | Leitura e manutenção difíceis. |
| 12 | LOW | `const self = this` e `let` onde caberia `const`; `console.log` como logging | `src/AppManager.js:26,29-33,45` | Estilo pré-ES6 e logs sem nível. |

### Projeto 3 — `task-manager-api` (Python/Flask + SQLAlchemy, já parcialmente organizado)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | Hash de senha com MD5 sem salt | `models/user.py:27-32` | MD5 é quebrável por força bruta/rainbow tables. |
| 2 | CRITICAL | `to_dict()` expõe o hash da senha — inclusive na resposta do `/login` e em `GET /users/<id>` | `models/user.py:21`, `routes/user_routes.py:33,209` | Vazamento de credenciais pela API. |
| 3 | CRITICAL | `SECRET_KEY` e senha SMTP hardcoded; `debug=True` | `app.py:13,34`, `services/notification_service.py:7-10` | Segredos versionados; debug expõe console interativo. |
| 4 | HIGH | Autenticação falsa (`'fake-jwt-token-' + id`) e nenhuma rota protegida | `routes/user_routes.py:210` | Qualquer um forja um token ou acessa tudo sem token. |
| 5 | HIGH | Rotas concentram validação, regra de negócio, serialização e persistência; camada `services/` existe mas não é usada; não há controllers | `routes/*.py` | A "organização" é só de pastas — a separação de responsabilidades não existe. |
| 6 | MEDIUM | N+1 — `User.query.get`/`Category.query.get` dentro do loop; um `count()` por status/prioridade | `routes/task_routes.py:41-57`, `routes/report_routes.py:15-28,55-68` | Dezenas de queries por request. |
| 7 | MEDIUM | Lógica de "overdue" e serialização copiadas em 4 lugares, ignorando `Task.is_overdue()` e `to_dict()` | `routes/task_routes.py:30-39,71-80`, `routes/user_routes.py:171-180`, `routes/report_routes.py:34-43` | Duplicação; regra muda em um lugar e diverge nos outros. |
| 8 | MEDIUM | `except:` sem tipo engolindo qualquer erro | `routes/task_routes.py:62,137`, `utils/helpers.py:46,49,88` | Esconde bugs (até `KeyboardInterrupt`) e dificulta diagnóstico. |
| 9 | MEDIUM | APIs deprecated: `Query.get()` (legado no SQLAlchemy 2.0) e `datetime.utcnow()` (deprecated no Python 3.12) | `routes/task_routes.py:42,67`, `models/task.py:15-16,52` | Quebram/geram warnings em versões atuais; equivalentes: `db.session.get()` e `datetime.now(timezone.utc)`. |
| 10 | LOW | Imports não usados (`os, sys, json, time`) e `type(x) == list` | `app.py:7`, `routes/task_routes.py:7,141` | Ruído; `isinstance` é o idiomático. |
| 11 | LOW | Constantes definidas em `utils/helpers.py:110-116` mas os valores seguem repetidos como literais nas rotas | `routes/task_routes.py:110,113`, `routes/user_routes.py:64,71` | Magic numbers/strings; a constante existe e não é usada. |
| 12 | LOW | Validação de e-mail duplicada (regex em `helpers.py` e de novo na rota) | `utils/helpers.py:21`, `routes/user_routes.py:61` | Duplicação de regra. |

### Resumo da análise manual

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| code-smells-project | 4 | 3 | 4 | 3 | 14 |
| ecommerce-api-legacy | 4 | 3 | 3 | 2 | 12 |
| task-manager-api | 3 | 2 | 4 | 3 | 12 |

## B) Construção da Skill

A skill está em `.claude/skills/refactor-arch/`, com cópias idênticas nos três projetos (verificado com `diff -r`).

```
refactor-arch/
├── SKILL.md                          # orquestração das 3 fases, regras invioláveis, erros comuns
└── references/
    ├── project-analysis.md           # Fase 1 — detecção de linguagem, framework, banco, domínio, endpoints, integrações externas
    ├── anti-patterns-catalog.md      # Fase 2 — 19 anti-patterns com sinais de detecção e severidade
    ├── audit-report-template.md      # Fase 2 — formato exato do relatório
    ├── mvc-guidelines.md             # Fase 3 — camadas, regras de dependência, estruturas-alvo por stack
    └── refactoring-playbook.md       # Fase 3 — 17 transformações com código antes/depois
```

| Área de conhecimento exigida | Arquivo |
|---|---|
| Análise de projeto | `references/project-analysis.md` |
| Catálogo de anti-patterns | `references/anti-patterns-catalog.md` |
| Template de relatório | `references/audit-report-template.md` |
| Guidelines de arquitetura | `references/mvc-guidelines.md` |
| Playbook de refatoração | `references/refactoring-playbook.md` |

### Decisões de design

- **`SKILL.md` como orquestrador enxuto (~230 linhas).** Ele define *o que* fazer em cada fase e *quando parar*; o conhecimento de domínio fica nas referências. Cada fase manda ler apenas os arquivos de que precisa, o que mantém o contexto pequeno.
- **Só Markdown, sem scripts nem hooks.** Um script de detecção ou refatoração ficaria preso a uma stack (ler `requirements.txt` não serve para Node). O agente executa as heurísticas com as ferramentas que já tem (`grep`, `curl`, leitura de arquivos). Hooks são automação do harness, não parte de uma skill, e a pausa da Fase 2 é garantida pela própria instrução.
- **Frontmatter só com campos da especificação aberta de Agent Skills** (`name`, `description`, `compatibility`, `metadata`). A skill modifica o projeto inteiro, então a `description` e o Quick Start dizem que ela só roda a pedido explícito do usuário; mesmo se acionada, nada é alterado antes da confirmação `[y/n]` da Fase 2.
- **Caminho do relatório por argumento** (`/refactor-arch ../reports/audit-project-1.md`). A skill não precisa saber que existe um "projeto 1"; o padrão é `audit-report.md` na raiz.
- **Regras invioláveis no topo:** nada é modificado antes do `y`; todo finding tem linha conferida; o contrato HTTP é preservado (com exceções explícitas: dados sensíveis, endpoints perigosos, corpo de erro padronizado); a Fase 3 só termina com validação executada.
- **Validação por baseline.** Antes de mudar qualquer linha, a Fase 3 sobe a aplicação original e grava as respostas de todos os endpoints do inventário; depois da refatoração, repete os mesmos requests e compara status e chaves do JSON.
- **Integrações validadas com o destino configurado.** A Fase 1 inventaria as integrações externas (e-mail, webhook, gateway). Na Fase 3, cada integração real é exercitada contra um fake local do protocolo (SMTP com `aiosmtpd`, fora do projeto): entrega com acentos, fake fora do ar e integração não configurada. Testar só no modo "não configurado" deixava passar mensagem malformada e exceção fora do `except`.
- **Blocos de saída fixos** (`PHASE 1: PROJECT ANALYSIS`, `ARCHITECTURE AUDIT REPORT`, `PHASE 3: REFACTORING COMPLETE`) para que a saída seja comparável entre execuções e projetos.

### Anti-patterns do catálogo e por quê

| ID | Anti-pattern | Severidade | Motivo de estar no catálogo |
|---|---|---|---|
| AP-01 | SQL Injection | CRITICAL | Presente em todo o Projeto 1; é o risco mais grave em SQL cru. |
| AP-02 | Credenciais hardcoded / debug ligado | CRITICAL | Os três projetos têm segredos versionados. |
| AP-03 | God Class / God Module | CRITICAL | `AppManager.js` e `models.py` — o problema central de arquitetura. |
| AP-04 | Senha insegura (plaintext, MD5, hash caseiro) | CRITICAL | Uma variação em cada projeto. |
| AP-05 | Exposição de dados sensíveis | CRITICAL | Senha em resposta, segredo no `/health`, cartão no log. |
| AP-06 | Endpoint perigoso sem autenticação | CRITICAL | `/admin/query` executa SQL arbitrário. |
| AP-07 | Regra de negócio no lugar errado | HIGH | Violação de MVC típica de projetos "organizados só por pasta". |
| AP-08 | Estado global mutável / sem DI | HIGH | Conexão global, `globalCache`, serviços instanciados dentro de funções. |
| AP-09 | Operação multi-etapa sem transação / callback hell | HIGH | Checkout e criação de pedido podem deixar dados inconsistentes. |
| AP-10 | Autenticação falsa ou ausente | HIGH | `fake-jwt-token-<id>`. |
| AP-11 | Query N+1 | MEDIUM | Queries dentro de loops nos três projetos. |
| AP-12 | Erro genérico e disperso | MEDIUM | `except:` e `str(e)` devolvido ao cliente. |
| AP-13 | Validação ausente ou duplicada | MEDIUM | Regras copiadas e divergentes entre criar/atualizar. |
| AP-14 | **API deprecated** | MEDIUM | Requisito do desafio; tabela antigo → moderno para Python, SQLAlchemy, Flask, Node e Express. |
| AP-15 | Lógica/serialização duplicada | MEDIUM | `to_dict()` e `is_overdue()` existem e são ignorados. |
| AP-16 | Magic numbers | LOW | Faixas de desconto, limites, listas de status. |
| AP-17 | `print`/`console.log` como logging | LOW | Notificações "simuladas" com print. |
| AP-18 | Nomes ruins, imports mortos | LOW | `u`, `e`, `p`, `cc`; `import os, sys, json` sem uso. |
| AP-19 | Integração externa frágil | MEDIUM (HIGH se a falha derruba a requisição) | E-mail montado com f-string e enviado com `sendmail` (só ASCII), sem timeout, falha que vira 500 depois do commit. Veio da revisão do Projeto 3. |

Cada entrada traz sinais de detecção concretos (padrões de código e comandos `grep` de partida), casos em que **não** é finding (para reduzir falsos positivos) e o padrão do playbook que corrige (P-01 a P-17).

### Como a skill ficou agnóstica de tecnologia

- **Nenhuma suposição de stack no `SKILL.md`:** toda decisão parte do que a Fase 1 detectou.
- **Heurísticas em tabela por evidência:** manifesto → linguagem; imports/uso → framework; padrões de conexão → banco; comandos de inventário de rotas para Flask, FastAPI, Django, Express etc.
- **Sinais de detecção descritos pelo conceito** ("query montada com dado do request", "query dentro de loop") e exemplificados em Python e JavaScript.
- **Estruturas-alvo por stack** no guideline (Flask e Express), mais uma seção específica para projetos já parcialmente organizados: reaproveitar camadas existentes em vez de reescrever.
- **Validação por HTTP**, que é igual para qualquer backend.
- **Agnóstica também de agente:** o `SKILL.md` não usa comandos nem variáveis de uma ferramenta específica (nada de `claude "..."` ou `$ARGUMENTS`); o argumento é descrito como "o texto passado na invocação", os diretórios de configuração de todos os agentes (`.claude/`, `.agents/`, `.codex/`, `.gemini/`, `.cursor/`) são ignorados, e os requisitos de ambiente (bash, grep, curl, runtime do projeto) ficam no campo `compatibility`.

### Desafios encontrados e como foram resolvidos

| Desafio | Solução |
|---|---|
| Python 3.14 do sistema sem `ensurepip`/`venv`; pins antigos | Ambientes criados com `uv` e Python 3.12. |
| npm 11 bloqueia o script de instalação nativo do `sqlite3` | `allowScripts` no `package.json` do Projeto 2 (commit próprio). |
| `skill-validator` bloqueou a skill: descrição sem escopo negativo | Adicionados "Not for…" na descrição e seções Overview, When to Use, Quick Start, Resources, Examples (TrustScore 95/100). |
| A sessão termina na pergunta `[y/n]` se o usuário não responde | Comportamento correto da pausa; a Fase 3 foi executada respondendo `y` na mesma sessão. |
| O domínio detectado na Fase 1 não ficava no relatório salvo | Campo `Domain` adicionado ao template (commit `5dff389`). Os relatórios atuais, gerados depois da correção, já trazem o campo. |
| Revisão: no Projeto 2 a Fase 3 aplicou só metade do F-07 (checkout em transação; a exclusão de usuário continuou sem transação, deixando matrículas e pagamentos órfãos) | Playbook ganhou o P-10b (exclusão com dependentes na mesma transação), o AP-09 passou a detectar `DELETE` que deixa órfãos e a Fase 3 quebra cada recomendação CRITICAL/HIGH em ações atômicas; adiar uma ação exige aprovação do usuário e aparece como ✗ (commit `eda525c`, validado com o `skill-validator`: 95/100). O Projeto 2 foi restaurado ao código legado e a skill rodou de novo. |
| 2ª revisão: findings CRITICAL/HIGH seguiam valendo no código gerado. No Projeto 3, `PUT /users/<id>` trocava a senha sem autenticação (tomada da conta do admin). No Projeto 1, usuários, pedidos e alteração de produtos seguiam abertos a anônimos, e cancelar um pedido não devolvia o estoque. Causa: o AP-10 recomendava "no mínimo proteger as rotas administrativas", o P-06 só tinha `require_admin`, o P-09 não tinha padrão de efeito inverso e a Fase 3 marcava ✓ pela ação feita, sem conferir a consequência | AP-06/AP-10 exigem proteção de **cada rota citada** e listam a rota com seu nível. O P-06 ganhou a matriz de acesso (público / autenticado / dono ou admin / admin), com `require_auth` e `require_self_or_admin`: a proteção vale para a rota inteira e campos de privilégio exigem admin. O P-09b devolve o estoque na transição para `cancelado`, na mesma transação. O template pede *Impact* como cenário observável, e a Fase 3 reproduz cada cenário no original e só dá ✓ quando ele deixa de acontecer (`skill-validator`: 96/100). Os três projetos foram restaurados ao código legado (commit `6d1ce62`) e a skill rodou de novo em todos. |
| Conferência da 2ª rodada contra o enunciado: no Projeto 2 a Fase 1 rodou, mas o bloco `PHASE 1: PROJECT ANALYSIS` não foi impresso (o agente foi direto ao relatório). No Projeto 3 a Fase 3 achou um falso positivo e reescreveu o relatório, inserindo `F-06 [WITHDRAWN]` entre dois HIGH (quebrava a ordem e o template, e o arquivo deixava de ser a saída da Fase 2) | A mensagem final da Fase 2 passou a ter três partes obrigatórias, nesta ordem: bloco `PHASE 1`, relatório e pergunta `[y/n]`. Nova regra inviolável: depois do `y` o relatório não muda; falso positivo comprovado na baseline vai para a seção `## Phase 3 notes`, acrescentada ao fim (formato no template). Duas linhas novas em "Erros comuns" (`skill-validator`: 96/100). Projetos 2 e 3 restaurados ao legado e executados de novo: nos dois, a pausa mostrou PHASE 1 → relatório → `[y/n]`, e o relatório do Projeto 3 ficou intacto (não houve falso positivo). |
| Avaliação da skill com o harness-eval (dois juízes LLM independentes, mais armadilhas plantadas) e revisão contra o enunciado: os `grep` sem aspas falhavam no zsh e, no bash, varriam `.venv`/`node_modules` (23 de 45 e 17 de 20 resultados vinham de dependências); a Fase 2 precisava da matriz de acesso, que só existia no playbook (Fase 3); literais dos 3 projetos no texto da skill; MEDIUM/LOW sem regra de correção; fronteira AP-06/AP-10 e escopo do AP-14 ambíguos; Quick Start, `$ARGUMENTS` e frontmatter presos ao Claude Code | Greps em bash com `--include` entre aspas e `$EXCL`; matriz de acesso movida para o catálogo; exemplos neutros; passo 3.2.5 e linha `All MEDIUM/LOW findings addressed`; fronteira explícita (tomada de conta e dado sensível → AP-06); AP-14 só com API deprecated de fato; ordem única de execução no SKILL.md §3.3; skill sem comandos ou campos de uma ferramenta específica. Os relatórios em `reports/` foram gerados com a versão anterior; o conteúdo segue válido (AP-10 já era HIGH e os MEDIUM/LOW já tinham sido corrigidos nas execuções). |
| 3ª revisão: no Projeto 3, com SMTP configurado, `POST /tasks` com `user_id` respondia 500 depois de gravar a task, e o e-mail nunca saía. O `send_email` gerado passava `f"Subject: ..."` com acento ("atribuída", "Olá") ao `sendmail`, que só aceita ASCII. O `except (SMTPException, OSError)` não pegava o `UnicodeEncodeError`, e a Fase 3 só tinha testado com SMTP desligado | Catálogo ganhou o AP-19 (integração externa frágil), e o AP-12 abriu exceção para o `except Exception` na fronteira da integração. Playbook ganhou o P-17: `EmailMessage` + `send_message`, timeout, `SMTP_FROM`/`SMTP_STARTTLS` vindos da config e falha registrada em log com retorno `False`, sem derrubar a requisição. A Fase 1 passou a inventariar as integrações, e o passo 3.4.6 da Fase 3 exercita cada uma contra um fake local: entrega com acentos, STARTTLS, fake fora do ar e integração não configurada (commit `c12c9b0`). |
| Na reexecução, o verificador independente achou outra regressão: o seed do Projeto 3 voltou a criar o admin com senha `'1234'` (a rodada anterior usava `SEED_*`). O AP-02 dizia só "seeds com senhas reais", e o agente não registrou o seed | AP-02 passou a nomear seed com senha literal (script ou SQL no boot), com `grep`s que pegam os três legados; P-02 ganhou o antes/depois com `SEED_*`; linha nova em "Erros comuns" (commit `cfdb3ae`, `skill-validator` 96/100). O Projeto 3 voltou ao legado e a skill rodou de novo do zero: o F-04 inclui `seed.py:19,26,33` e o F-14 (AP-19) aponta o SMTP. Os Projetos 1 e 2 não foram reexecutados: os `grep` do AP-19 não acham integração de rede neles (notificação e pagamento são simulados, só log), e os relatórios deles já registravam a senha do seed no AP-02, com o código já usando `SEED_*`. |
| Encerrar servidores de teste sem matar outros processos | Regra na skill: iniciar com `setsid` e encerrar o grupo pelo PID, nunca `pkill` por nome. |

## C) Resultados

### Resumo dos relatórios de auditoria

| Projeto | Stack detectada | Domínio | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|---|---|
| `code-smells-project` | Python 3.12 + Flask 3.1.1, SQLite (sqlite3 cru) | E-commerce API (produtos, usuários, pedidos, relatório de vendas) | 6 | 4 | 5 | 3 | **18** |
| `ecommerce-api-legacy` | Node.js + Express ^4.18.2, SQLite em memória (sqlite3, callbacks) | LMS com checkout (usuários, cursos, matrículas, pagamentos, logs de auditoria) | 5 | 5 | 5 | 3 | **18** |
| `task-manager-api` | Python 3.12 + Flask 3.0.0, SQLite via Flask-SQLAlchemy | Gerenciador de tarefas (tasks, users, categories) | 5 | 3 | 6 | 3 | **17** |

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md). Todos os problemas da Análise Manual foram encontrados pela skill, que ainda achou outros (ex.: quantidade negativa no pedido aumenta o estoque; login sem corpo gera 500; no Projeto 2, checkout com e-mail já cadastrado matricula a conta de outra pessoa sem pedir a senha; no Projeto 3, e-mail montado com string que falharia com qualquer acento).

O relatório do Projeto 3 foi gerado com a versão atual da skill (19 anti-patterns, 17 padrões). Os dos Projetos 1 e 2 vieram da versão anterior: o que mudou desde então (AP-19 e a regra explícita de seed) não altera os achados deles (ver Desafios).

### Estrutura antes × depois

**Projeto 1 — `code-smells-project`**

```
ANTES                         DEPOIS
app.py                        app.py                      # entry point (python app.py)
controllers.py                .env.example
models.py                     src/
database.py                   ├── app.py                  # create_app(): composition root
requirements.txt              ├── config/{settings,constants}.py
                              ├── database.py             # conexão por request (flask.g), schema, seed
                              ├── errors.py
                              ├── models/{produto,usuario,pedido}_model.py
                              ├── controllers/{produto,usuario,pedido,relatorio,sistema}_controller.py, validators.py
                              ├── views/{produto,usuario,pedido,relatorio,sistema}_routes.py
                              ├── services/{password,token,notification}_service.py
                              └── middlewares/{error_handler,auth}.py   # require_auth / require_self_or_admin / require_admin
```

**Projeto 2 — `ecommerce-api-legacy`**

```
ANTES                         DEPOIS
src/app.js                    src/app.js                  # entry point (npm start): cria db e config e chama listen
src/AppManager.js             src/server.js               # createApp({ db, config }): composition root
src/utils.js                  src/config/{index,constants}.js
                              src/database/{connection,schema}.js   # sqlite3 promisificado + transações
                              src/errors.js
                              src/models/{course,user,enrollment,payment,auditLog,report}Model.js
                              src/controllers/{checkout,report,user}Controller.js, validators.js
                              src/routes/{checkout,admin,user}Routes.js
                              src/services/{password,payment}Service.js
                              src/middlewares/{auth,errorHandler}.js
                              src/utils/{logger,asyncHandler}.js
                              .env.example
```

**Projeto 3 — `task-manager-api`** (reorganizado aproveitando as camadas existentes)

```
ANTES                         DEPOIS
app.py                        app.py                      # create_app(): composition root
database.py                   database.py
seed.py                       seed.py                     # usa create_app(); senhas via SEED_* ou geradas
models/{task,user,category}   models/{task,user,category} # serialização segura, agregações, SQLAlchemy 2.x
routes/{task,user,report}     routes/{task,user,report,category,system}_routes.py   # só binding HTTP
services/notification         services/notification_service.py   # EmailMessage, timeout, falha isolada (P-17)
                              services/{password,token}_service.py                  # scrypt; token assinado
utils/helpers.py (sem uso)    utils/time.py               # substitui datetime.utcnow()
                              controllers/{task,user,category,report}_controller.py, validators.py, access.py   # novo
                              config/{settings,constants}.py                                        # novo
                              middlewares/{error_handler,auth}.py                                   # novo
                              errors.py, .env.example                                                # novo
```

### Validação das aplicações

Para cada projeto, a versão original (exportada do commit inicial) e a refatorada foram executadas **lado a lado** e receberam os mesmos requests; foram comparados status code e formato recursivo das chaves do JSON. Rotas que passaram a exigir credencial foram chamadas com credencial válida (devem bater com a baseline) e sem ela (401).

Além disso, cada finding CRITICAL/HIGH ganhou **cenários de Impact**: a consequência descrita no relatório vira uma sequência de requests ou uma consulta ao banco. Primeiro ela é reproduzida na app original e depois tem de deixar de acontecer na refatorada (Fase 3, passos 3.1.5 e 3.4.3).

| Projeto | Boot | Status iguais à baseline | Cenários de Impact (CRITICAL/HIGH) | Diferenças (todas intencionais) |
|---|---|---|---|---|
| 1 | `python app.py` ✓ | 29/34 | 25/25 ✓ | `/admin/query` removido; `senha` fora de `/usuarios`; `secret_key`/`db_path`/`debug` fora do `/health`; `token` novo no login; entrada inválida que dava 500 agora dá 400 |
| 2 | `npm start` ✓ | 8/8 nos status (a mensagem do `DELETE` mudou, e o relatório depois dele não mostra mais alunos "Unknown") | 18/18 ✓ | rotas admin exigem `Authorization: Bearer <ADMIN_TOKEN>`; checkout com e-mail existente exige a senha da conta; `DELETE` apaga os dependentes e dá 404 para id inexistente |
| 3 | `python app.py` ✓ | 42/44 idênticos em status e corpo (ignorando campos voláteis e o `password` removido); as 2 diferenças são 500 → 400 | 26/26 ✓ | campo `password` (hash) removido de usuário/login; `token` assinado no lugar de `fake-jwt-token-<id>`; entrada inválida que dava 500 com a página de debug agora dá 400 JSON |

**Integrações externas (passo 3.4.6).** Só o Projeto 3 tem integração de rede real: e-mail SMTP de atribuição de task. Nos Projetos 1 e 2, notificação e gateway de pagamento são simulados (só log). A skill subiu um servidor SMTP falso (`aiosmtpd`) fora do projeto e apontou a app para ele pelo ambiente:

| Cenário | `POST /tasks` com `user_id` | Resultado |
|---|---|---|
| SMTP sem TLS | 201 (e `PUT` reatribuindo: 200) | 2 e-mails recebidos; assunto `Nova task atribuída: ...` e corpo `Olá ...` decodificados com os acentos; remetente de `SMTP_FROM` |
| SMTP com STARTTLS (certificado verificado) | 201 | e-mail recebido |
| Servidor SMTP fora do ar | 201 | task gravada uma vez; `Falha ao enviar e-mail` + `ConnectionRefusedError` no log |
| SMTP não configurado | 201 | log `SMTP não configurado; e-mail ... não enviado` |

O mesmo verificador independente, rodado contra a refatoração anterior (a que o revisor testou), reproduz o defeito: 500 com STARTTLS e nenhum e-mail entregue (`check-project3-previous.txt`).

Logs completos em [`reports/evidence/`](reports/evidence/):
- `baseline-project-N.txt`: requests e cenários de Impact contra o original.
- `after-project-N.txt`: os mesmos requests e cenários contra o código refatorado (no Projeto 2, também os cenários de banco do harness; no Projeto 3, também a comparação com a baseline e a integração SMTP).
- `skill-phase3-project-N.txt`: bloco `PHASE 3: REFACTORING COMPLETE` gerado pela skill.
- `independent-check.txt`: verificação independente dos três projetos (abaixo).
- `scripts/check_project3.py`: script da verificação independente do Projeto 3 (controle de acesso e SMTP); `check-project3-after.txt` é a saída contra o código atual e `check-project3-previous.txt` a saída contra a refatoração anterior.

Trecho do log do Projeto 2 (antes: `Processando cartão 4111222233334444 na chave pk_live_1234567890abcdef`):

```
> node src/app.js
[2026-12-16T17:17:21.846Z] INFO LMS API rodando na porta 3000
[2026-12-16T17:17:23.716Z] INFO Processando pagamento de 497 no cartão final 4444
```

Checagens de segurança e de regra de negócio (antes = código legado, depois = código gerado pela skill). As linhas marcadas com † reproduzem os problemas apontados na 2ª revisão; as marcadas com ‡, o da 3ª revisão (SMTP). O resultado "depois" foi conferido por um script independente, escrito fora da execução da skill, que sobe cada app com banco temporário (e, no Projeto 3, servidores SMTP falsos): 84/84 checks OK nos três projetos ([`reports/evidence/independent-check.txt`](reports/evidence/independent-check.txt)).

| Projeto | Teste | Antes | Depois |
|---|---|---|---|
| 1 | `POST /login` com `email="admin@loja.com' --"` | 200, entra como admin | 401 |
| 1 | `POST /admin/query` | executa SQL arbitrário | 404 (removido) |
| 1 | `POST /admin/reset-db` sem token / cliente | 200, apaga tudo | 401 / 403 |
| 1 † | `GET /usuarios`, `GET /usuarios/<id>`, `GET /pedidos`, `GET /pedidos/usuario/<id>` anônimos | 200 | 401 (cliente lendo dados de outro: 403) |
| 1 † | `POST`/`PUT`/`DELETE /produtos` anônimos | 201/200/200 | 401 (cliente: 403) |
| 1 † | `POST /pedidos` e `PUT /pedidos/<id>/status` anônimos | 201/200 | 401 |
| 1 † | Estoque ao cancelar pedido de 3 unidades (10 → 7) | continua 7 | volta a 10; cancelar de novo mantém 10; reativar baixa para 7 |
| 1 | `POST /pedidos` com o mesmo produto em dois itens além do estoque | 201, estoque negativo | 400, rollback |
| 1 | Login do admin com a senha do seed antigo (`admin123`) | 200 | 401 (senha vem de `SEED_ADMIN_PASSWORD`) |
| 2 | `GET /api/admin/financial-report` sem token | 200 | 401 |
| 2 | `DELETE /api/users/1` sem token | 200 | 401 |
| 2 | Matrículas/pagamentos do usuário após `DELETE /api/users/1` | ficam órfãos (relatório mostra aluno "Unknown" com receita) | 0 linhas; relatório sem o aluno apagado |
| 2 | Falha simulada no `INSERT` do pagamento | 500, matrícula criada sem pagamento | 500, rollback completo |
| 2 | Falha simulada no `INSERT` do log de auditoria | 200, checkout sem auditoria | 500, rollback completo |
| 2 | Checkout com o e-mail de outro usuário e senha errada | 200, matrícula criada na conta dele | 401 |
| 3 † | `PUT /users/1 {"password":"x"}` anônimo e depois login do admin com `x` | 200 e login aceito (conta do admin tomada) | 401; login com `x` recusado; senha original continua valendo |
| 3 | `PUT /users/1` com token de outro usuário / `PUT /users/<próprio> {"role":"admin"}` | 200 / 200 | 403 / 403 |
| 3 | `DELETE /users/<id>` sem token / usuário comum apagando outra conta | 200 | 401 / 403 |
| 3 | `PUT`/`DELETE /tasks/<id>` (task do admin) por usuário comum | 200, task alterada/apagada | 403 |
| 3 | `GET /tasks` (listagem global) por usuário comum | 200, tasks de todos | 403; as próprias via `GET /users/<id>/tasks` (200), as de outro usuário: 403 |
| 3 | `POST /categories` e `GET /reports/summary` por usuário comum | 201 / 200 | 403 / 403 |
| 3 | `Authorization: Bearer fake-jwt-token-1` | aceito (formato falso) | 401 |
| 3 | `POST /users` com `role=admin` anônimo / usuário comum | 201 / 201 | 403 / 403, nenhuma conta criada |
| 3 | Login do admin com a senha do seed antigo (`1234`) | 200 | 401 (senha vem de `SEED_ADMIN_PASSWORD` ou é gerada) |
| 3 ‡ | `POST /tasks` com `user_id`, SMTP com STARTTLS, título com acento | legado: notificação nunca chamada; refatoração anterior: **500 com a task já gravada**, e-mail não sai | 201, e-mail entregue com os acentos |
| 3 ‡ | Idem, SMTP sem TLS | refatoração anterior: 201, nenhum e-mail (STARTTLS incondicional) | 201, e-mail entregue; remetente de `SMTP_FROM` |
| 3 ‡ | Idem, servidor SMTP fora do ar | — | 201, task gravada uma vez, falha no log |

### Mudanças de comportamento intencionais

- **Projeto 1:**
  - O login devolve um `token` assinado; as outras chaves não mudam.
  - Usuários, pedidos, alteração de catálogo e relatório exigem `Authorization: Bearer <token>`, conforme a matriz de acesso do relatório (F-07). Leitura do catálogo, cadastro e login continuam públicos. Um cliente só cria pedido para si mesmo.
  - `/admin/reset-db` exige admin e `/admin/query` foi removido.
  - Cancelar um pedido devolve o estoque uma única vez, e tirar um pedido de `cancelado` baixa o estoque de novo.
  - Produto já vendido é desativado em vez de apagado, para não deixar itens de pedido órfãos.
  - As senhas dos usuários do seed vêm de `SEED_ADMIN_PASSWORD`, `SEED_JOAO_PASSWORD` e `SEED_MARIA_PASSWORD`. Sem elas, são aleatórias e não aparecem no log. Senhas em texto puro de um `loja.db` antigo viram hash no boot.
- **Projeto 2:**
  - Relatório financeiro e exclusão de usuário exigem `Authorization: Bearer <ADMIN_TOKEN>`. Sem `ADMIN_TOKEN`, a app gera um valor aleatório que não aparece em lugar nenhum, então as duas rotas ficam inacessíveis.
  - O checkout continua público (é compra com cadastro). Conta nova exige `pwd`, sem a senha padrão `123456`. Com um e-mail já cadastrado, exige a senha do dono da conta.
  - A senha do usuário do seed vem de `SEED_USER_PASSWORD` (antes era `123` fixa); sem ela, é aleatória.
  - Checkout e exclusão de usuário rodam numa única transação. Se o log de auditoria falhar, o checkout inteiro é desfeito.
  - A exclusão de usuário apaga, na mesma transação, os pagamentos e as matrículas do usuário (antes ficavam órfãos). Ela responde com mensagem nova e dá 404 para id inexistente.
  - Os erros continuam em texto puro, como no contrato original.
- **Projeto 3:**
  - O login devolve um token assinado com expiração.
  - Toda rota fora de `/`, `/health`, `/login` e `POST /users` exige token, conforme a matriz do F-01/F-06:
    - `GET`/`PUT`/`DELETE /users/<id>`, inclusive a troca de senha, só pelo dono ou por admin; `role` e `active` só por admin.
    - `POST /users` com `role` diferente de `user` só por admin.
    - Listagens globais (`GET /tasks`, `/tasks/search`, `/tasks/stats`, `GET /users`) e relatório geral só por admin. Cada usuário vê as próprias tasks em `GET /users/<id>/tasks` e o próprio relatório em `/reports/user/<id>`.
    - `GET`/`PUT`/`DELETE /tasks/<id>` só pelo dono da task ou por admin. Quem não é admin só cria tasks para si mesmo (sem `user_id`, a task fica com ele) e não reatribui.
    - Categorias: leitura para autenticados, escrita só por admin.
  - As senhas dos usuários do seed vêm de `SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD` e `SEED_MANAGER_PASSWORD`. Sem elas, `seed.py` gera senhas aleatórias e as mostra no terminal.
  - Atribuir ou reatribuir uma task envia e-mail ao responsável quando `SMTP_HOST` está definido (antes o service existia, mas nunca era chamado). Falha no envio fica no log e não muda a resposta. Variáveis novas: `SMTP_FROM`, `SMTP_STARTTLS` e `SMTP_TIMEOUT`.
  - Hashes MD5 existentes são migrados para scrypt no próximo login.
  - Erros saem sempre em JSON `{"error": ...}`, inclusive 404/405/415. Entrada de tipo inválido dá 400 em vez de 500.
  - Debug desligado por padrão e servidor em `127.0.0.1` (ajustável por `FLASK_DEBUG` e `HOST`).

### Checklist de validação

| Item | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | ✓ | ✓ | ✓ |
| Framework detectado corretamente | ✓ | ✓ | ✓ |
| Domínio da aplicação descrito corretamente | ✓ | ✓ | ✓ |
| Número de arquivos condiz com a realidade | ✓ (4) | ✓ (3) | ✓ (15) |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template | ✓ | ✓ | ✓ |
| Cada finding tem arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Findings ordenados por severidade | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ (18) | ✓ (18) | ✓ (17) |
| Detecção de APIs deprecated | ✓ | ✓ | ✓ |
| Pausa e pede confirmação antes da Fase 3 | ✓ | ✓ | ✓ |
| **Fase 3 — Refatoração** | | | |
| Estrutura de diretórios segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída (sem hardcoded) | ✓ | ✓ | ✓ |
| Models criados para abstrair dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ | ✓ | ✓ |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ | ✓ | ✓ |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem corretamente | ✓ | ✓ | ✓ |
| Impact de cada CRITICAL/HIGH deixou de acontecer | ✓ (25/25) | ✓ (18/18) | ✓ (26/26) |
| Integrações externas exercitadas com fake local | n/a (notificação simulada) | n/a (gateway simulado) | ✓ (SMTP: entrega, STARTTLS, fora do ar, não configurado) |

### Observações sobre stacks diferentes

- **Mesmas referências, achados específicos por stack.** Em Python a skill apontou `datetime.utcnow()` e `Query.get()`; em Node, a API de callbacks do `sqlite3` e `const self = this`. O catálogo descreve o conceito e a tabela de deprecated cobre cada ecossistema.
- **Projeto desestruturado × parcialmente organizado.** Nos projetos 1 e 2 a skill criou a estrutura do zero (`src/`). No projeto 3 classificou a arquitetura como "parcialmente em camadas" (as pastas existem, mas as rotas concentram validação, regra, consultas e serialização), manteve `models/`, `routes/` e `services/` e introduziu apenas o que faltava (controllers, config, middlewares), seguindo a seção específica do guideline.
- **Entry point preservado.** `python app.py` e `npm start` continuam funcionando sem mudar o manifesto; no Node, `src/app.js` continua sendo o entry point e o composition root `createApp({ db, config })` foi para `src/server.js`.
- **Mesma matriz de acesso, níveis diferentes por domínio.** No Projeto 1 há login de cliente, então aparecem os quatro níveis (público, autenticado, dono ou admin, admin). No Projeto 2 não existe login de usuário final, e as rotas protegidas usam só o nível admin (token de configuração). No Projeto 3 o login já existia (com token falso) e passou a emitir token assinado; a matriz usa autenticado, dono ou admin, e admin.
- **Integrações:** a Fase 1 classifica cada integração como real ou simulada. Só a real (SMTP no Projeto 3) passa pelo fake local na Fase 3; as simuladas (notificação no Projeto 1, gateway no Projeto 2) só precisam não vazar dados no log.
- **Dependências:** nenhuma biblioteca nova. Hashing com Werkzeug (Python) e `crypto.scrypt` (Node); tokens com `itsdangerous`, que já vem com o Flask.

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado
- Python 3.10+ (testado com 3.12) e Node.js 18+ (testado com 26)

### Executar a skill

A Fase 2 pausa e pede confirmação, então rode no **modo interativo** (sem `-p`) e responda `y`:

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```

Sem argumento, o relatório é salvo em `audit-report.md` na raiz do projeto.

### Validar que a refatoração funcionou

```bash
# Projeto 1 — Python/Flask
cd code-smells-project
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
SEED_ADMIN_PASSWORD=troque-me SECRET_KEY=dev .venv/bin/python app.py
curl -s localhost:5000/produtos                                  # público
curl -s -o /dev/null -w '%{http_code}\n' localhost:5000/usuarios  # 401
TOKEN=$(curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"email":"admin@loja.com","senha":"troque-me"}' localhost:5000/login | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s -H "Authorization: Bearer $TOKEN" localhost:5000/usuarios  # 200, sem senha

# Projeto 2 — Node/Express
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=troque-me npm start
curl -s -o /dev/null -w '%{http_code}\n' localhost:3000/api/admin/financial-report       # 401
curl -s -H 'Authorization: Bearer troque-me' localhost:3000/api/admin/financial-report   # 200
# outros requests de exemplo em api.http (defina @adminToken com o valor de ADMIN_TOKEN)

# Projeto 3 — Python/Flask
cd task-manager-api
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
SEED_ADMIN_PASSWORD=1234 .venv/bin/python seed.py   # sem SEED_*, as senhas são aleatórias e aparecem no terminal
SECRET_KEY=dev .venv/bin/python app.py
curl -s -o /dev/null -w '%{http_code}\n' -X PUT -H 'Content-Type: application/json' \
  -d '{"password":"x"}' localhost:5000/users/1                     # 401: ninguém troca a senha do admin
TOKEN=$(curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"email":"joao@email.com","password":"1234"}' localhost:5000/login | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s -H "Authorization: Bearer $TOKEN" localhost:5000/tasks     # 200 (admin)

# Projeto 3 — notificação com SMTP configurado (servidor falso fora do projeto)
python3 -m venv /tmp/smtp-fake && /tmp/smtp-fake/bin/pip install -q aiosmtpd
/tmp/smtp-fake/bin/python -u -m aiosmtpd -n -l 127.0.0.1:2525 &     # imprime cada e-mail (assunto em RFC 2047: =?utf-8?q?...?=)
SMTP_HOST=127.0.0.1 SMTP_PORT=2525 SMTP_STARTTLS=0 SMTP_FROM=noreply@localhost SECRET_KEY=dev .venv/bin/python app.py
curl -s -w '\n%{http_code}\n' -X POST -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" \
  -d '{"title":"Revisão de código","user_id":2}' localhost:5000/tasks   # 201; o e-mail aparece no servidor falso

# Verificação independente do Projeto 3 (acesso + SMTP com e sem TLS, fora do ar, não configurado)
cd .. && python3 reports/evidence/scripts/check_project3.py "$PWD/task-manager-api" "$PWD/task-manager-api/.venv/bin/python" /tmp/smtp-fake/bin/python
```

As variáveis de ambiente de cada projeto estão documentadas no respectivo `.env.example`. Para comparar com o comportamento original, as respostas de antes da refatoração estão em `reports/evidence/baseline-project-N.txt`.
