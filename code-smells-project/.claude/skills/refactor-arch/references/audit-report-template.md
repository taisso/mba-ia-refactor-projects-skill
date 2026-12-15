# Template do Relatório de Auditoria (Fase 2)

O relatório é salvo em Markdown no caminho recebido como argumento e impresso na conversa. Siga a estrutura **exatamente** — seções, ordem e rótulos dos campos.

## Regras de preenchimento

1. **Ordem:** todos os CRITICAL, depois HIGH, depois MEDIUM, depois LOW.
2. **ID do finding:** `F-01`, `F-02`... na ordem em que aparecem (já ordenados).
3. **File:** caminho relativo à raiz do projeto + linha(s) exatas. Formatos aceitos: `app.py:7`, `models.py:28-41`, `models.py:28,48,58`. Vários arquivos: um por linha no campo, separados por `; `.
4. **Domain:** o mesmo domínio descrito na Fase 1 (ex.: "Task Manager (tarefas, categorias, usuários, relatórios)").
5. **Anti-pattern:** ID e nome do catálogo (ex.: `AP-01 SQL Injection`).
6. **Description:** o que foi encontrado, citando o trecho problemático (curto, entre crases).
7. **Impact:** consequência concreta (segurança, manutenção, performance).
8. **Recommendation:** ação + referência ao padrão do playbook (`P-xx`). Quando o finding cobre mais de uma operação ou local (ex.: checkout **e** exclusão), nomeie cada ação explicitamente — a Fase 3 transforma cada uma em um item verificável.
9. **Summary** confere com a contagem real dos findings.
10. A seção **Deprecated APIs** é obrigatória (lista ou "Nenhuma API deprecated detectada").
11. Idioma: rótulos em inglês (como abaixo); descrições podem ser em português.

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
````

## Exemplo de finding bem preenchido

```markdown
### F-01 [CRITICAL] SQL Injection em queries de produtos, usuários e pedidos
- **Anti-pattern:** AP-01 SQL Injection
- **File:** models.py:28,48-49,58-60,68,92,110,127-128
- **Description:** Queries montadas por concatenação com dados do request, ex.: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`.
- **Impact:** Bypass de login com `' OR '1'='1` e leitura/alteração arbitrária do banco.
- **Recommendation:** Usar queries parametrizadas com placeholders `?` em todos os acessos (Playbook P-01).
```

## Exemplo de finding mal preenchido (não faça)

```markdown
### [CRITICAL] SQL Injection
File: models.py (várias linhas)
Description: Tem SQL injection.
```
Problemas: sem ID, sem linhas exatas, sem trecho, sem impacto nem referência ao playbook.
