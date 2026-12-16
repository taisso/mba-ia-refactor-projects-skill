# Template do Relatório de Auditoria (Fase 2)

O relatório é salvo em Markdown no caminho recebido como argumento e impresso na conversa. Siga a estrutura **exatamente** — seções, ordem e rótulos dos campos.

## Regras de preenchimento

1. **Ordem:** todos os CRITICAL, depois HIGH, depois MEDIUM, depois LOW.
2. **ID do finding:** `F-01`, `F-02`... na ordem em que aparecem (já ordenados).
3. **File:** caminho relativo à raiz do projeto + linha(s) exatas. Formatos aceitos: `app.py:7`, `models.py:28-41`, `models.py:28,48,58`. Vários arquivos: na mesma linha do campo, separados por `; ` (ex.: `models.py:28,48; app.py:7`).
4. **Domain:** o mesmo domínio descrito na Fase 1 (ex.: "Biblioteca (livros, empréstimos, membros)").
5. **Anti-pattern:** ID e nome do catálogo (ex.: `AP-01 SQL Injection`).
6. **Description:** o que foi encontrado, citando o trecho problemático (curto, entre crases).
7. **Impact:** consequência concreta (segurança, manutenção, performance). Em CRITICAL/HIGH, escreva-a como cenário observável: quem faz o quê e o que acontece (ex.: "cliente anônimo envia `PUT /users/1` com `password` e passa a logar como admin"; "cancelar um empréstimo não devolve o exemplar ao acervo"). Se há mais de uma consequência, liste cada uma separada por `; `. A Fase 3 reproduz cada cenário antes e confere que ele deixou de acontecer depois.
8. **Recommendation:** ação + referência ao padrão do playbook (`P-xx`). Quando o finding cobre mais de uma operação ou local (ex.: checkout **e** exclusão), nomeie cada ação explicitamente — a Fase 3 transforma cada uma em um item verificável. Em findings AP-06/AP-10, liste **cada rota** com seu nível de acesso (seção "Matriz de acesso" do catálogo), sem deixar rota citada "para decisão de negócio".
9. **Summary** confere com a contagem real dos findings.
10. A seção **Deprecated APIs** é obrigatória (lista ou "Nenhuma API deprecated detectada").
11. Idioma: rótulos em inglês (como abaixo); descrições podem ser em português.
12. **Depois da confirmação, só acréscimo.** A Fase 3 não altera findings, numeração, ordem, Summary nem Total. A única mudança permitida é acrescentar, depois do bloco `Total`, a seção `## Phase 3 notes` com uma linha por finding que a baseline provou ser falso positivo. Sem falso positivo, a seção não existe.

## Estrutura

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório>
Stack:   <Linguagem> + <Framework versão>
Domain:  <domínio da aplicação + entidades principais, da Fase 1>
Database: <engine + estilo de acesso>
Files:   <N> analyzed | ~<LOC> lines of code
Architecture: <classificação da Fase 1>
Date:    <YYYY-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

| Severity | Count | Findings |
|---|---|---|
| CRITICAL | <n> | F-01, F-02, ... |
| HIGH | <n> | ... |
| MEDIUM | <n> | ... |
| LOW | <n> | ... |

## Findings

### F-01 [CRITICAL] <Título curto>
- **Anti-pattern:** AP-xx <nome>
- **File:** <arquivo:linhas>
- **Description:** <o que foi encontrado, com trecho `...`>
- **Impact:** <consequência>
- **Recommendation:** <ação> (Playbook P-xx)

### F-02 [CRITICAL] ...

...

## Deprecated APIs
| Location | Deprecated usage | Modern replacement |
|---|---|---|
| <arquivo:linha> | `<uso>` | `<equivalente>` |

## Endpoint Inventory
| Method | Path | Handler |
|---|---|---|
| GET | /exemplo | arquivo:linha |

## Proposed Target Structure
<árvore MVC proposta para este projeto, conforme mvc-guidelines.md>

================================
Total: <N> findings
================================

## Phase 3 notes
- F-xx — false positive: <cenário rodado na app original e resultado; mecanismo no código (arquivo:linha) que impede a consequência>
````

A seção `## Phase 3 notes` só aparece se a Fase 3 encontrar falso positivo (regra 12); a Fase 2 nunca a escreve.

## Exemplo de finding bem preenchido

```markdown
### F-01 [CRITICAL] SQL Injection em queries de login, busca e empréstimos
- **Anti-pattern:** AP-01 SQL Injection
- **File:** models.py:28,48-49,58-60; routes.py:112
- **Description:** Queries montadas por concatenação com dados do request, ex.: `"SELECT * FROM members WHERE email = '" + email + "' AND password = '" + password + "'"`.
- **Impact:** cliente anônimo envia `POST /login` com email `' OR '1'='1' --` e entra como o primeiro usuário (admin); cliente anônimo envia `GET /books?q=' ; DELETE FROM loans; --` e apaga os empréstimos.
- **Recommendation:** Usar queries parametrizadas com placeholders `?` em todos os acessos — login (`models.py:28`), busca (`models.py:48-49`), empréstimos (`models.py:58-60`, `routes.py:112`) (Playbook P-01).
```

## Exemplo de finding mal preenchido (não faça)

```markdown
### [CRITICAL] SQL Injection
File: models.py (várias linhas)
Description: Tem SQL injection.
```
Problemas: sem ID, sem linhas exatas, sem trecho, sem impacto nem referência ao playbook.
