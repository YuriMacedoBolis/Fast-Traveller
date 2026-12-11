# Relatório SAST — Fast Traveller

Análise estática de segurança do código-fonte e das dependências do projeto.

---

## 1. Identificação da análise

| Item | Valor |
| :--- | :--- |
| Projeto | Fast Traveller |
| Repositório | https://github.com/YuriMacedoBolis/Fast-Traveller |
| Commit analisado | `bb2c4e0` |
| Branch | `main` |
| Data da execução | 10/12/2026 |
| Ambiente | Windows 11, Python 3.13.17 |
| Responsável | Yuri Macedo Bolis |

### Ferramentas utilizadas

| Ferramenta | Versão | Finalidade |
| :--- | :--- | :--- |
| Bandit | 1.9.4 | Análise estática do código Python |
| pip-audit | 2.10.1 | Vulnerabilidades conhecidas nas dependências |
| `manage.py check --deploy` | Django 5.2 | Verificação das configurações de produção |

### Escopo

Todo o código-fonte do projeto: aplicações `core`, `contas` e `viagens`, incluindo
os arquivos de teste. Foram excluídos o diretório `venv/` (bibliotecas de terceiros,
cobertas pelo pip-audit) e `staticfiles/` (arquivos estáticos gerados).

**Total analisado pelo Bandit:** 1.596 linhas de código.

### Comandos executados

```bash
bandit -r . -x ./venv,./staticfiles -f json -o docs/seguranca/sast/bandit_completo.json
pip-audit -r requirements.txt -f json -o docs/seguranca/sast/pip_audit_inicial.json
DJANGO_DEBUG=False python manage.py check --deploy
```

---

## 2. Resultados da análise inicial

### 2.1 Bandit — código-fonte

| Severidade | Quantidade |
| :--- | :-: |
| Alta | 0 |
| Média | 0 |
| **Baixa** | **6** |
| **Total** | **6** |

Todos os 6 achados são do mesmo tipo (`B106 — hardcoded_password_funcarg`) e estão
localizados exclusivamente em arquivos de teste:

| Arquivo | Linhas | Achado |
| :--- | :--- | :--- |
| `viagens/tests/test_api_viagens.py` | 16, 19 | senha literal `'senha-forte-123'` |
| `viagens/tests/test_views_web.py` | 17, 20, 36, 64 | senha literal `'senha12345'` |

### 2.2 pip-audit — dependências

| Pacote | Versão | Vulnerabilidades distintas |
| :--- | :--- | :-: |
| **Django** | **5.2.9** | **26** |
| djangorestframework | 3.18.3 | 0 |
| drf-spectacular | 0.30.0 | 0 |
| psycopg[binary] | 3.3.9 | 0 |
| dj-database-url | 3.1.2 | 0 |
| gunicorn | 27.0.1 | 0 |
| whitenoise[brotli] | 6.12.0 | 0 |
| requests | 2.34.2 | 0 |
| python-dotenv | 1.2.4 | 0 |

Identificadores encontrados: PYSEC-2026-42 a 55, PYSEC-2026-197 a 201,
PYSEC-2026-2090 a 2092, PYSEC-2026-2448, PYSEC-2026-2449, PYSEC-2026-3717 e
PYSEC-2026-4035.

### 2.3 Django `check --deploy`

Nenhum problema identificado. As configurações de produção já estavam corretas:
`DEBUG=False`, `SECURE_SSL_REDIRECT`, HSTS ativado, `SESSION_COOKIE_SECURE`,
`CSRF_COOKIE_SECURE` e `SECURE_PROXY_SSL_HEADER` configurados no bloco condicional
de produção do `core/settings.py`.

---

## 3. Classificação e priorização

| # | Achado | Severidade | Probabilidade | Prioridade | Decisão |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | Django 5.2.9 com 26 vulnerabilidades conhecidas | **Alta** | Alta | **P1** | Corrigir |
| 2 | Senhas literais em arquivos de teste (6x `B106`) | Baixa | Baixa | P3 | Falso positivo |

**Critério de priorização:** foi considerada a combinação entre a severidade técnica
do achado e a possibilidade real de exploração no contexto desta aplicação. O achado
1 afeta o framework que atende todas as requisições em produção e possui correção
disponível, o que o torna prioridade máxima. O achado 2 não é explorável, conforme
análise abaixo.

---

## 4. Análise dos falsos positivos

Os 6 achados `B106` do Bandit foram classificados como **falsos positivos**, pelos
seguintes motivos:

1. **Localização.** Todas as ocorrências estão em arquivos dentro de
   `viagens/tests/`, que não são distribuídos nem executados em produção.
2. **Natureza do dado.** São senhas de usuários fictícios criados e destruídos pelo
   próprio teste, em um banco de dados temporário que o Django cria e apaga a cada
   execução (`test_...`). Não correspondem a nenhuma credencial real.
3. **Necessidade técnica.** Um teste de autenticação precisa conhecer a senha que
   usou para criar o usuário, para então validar o login. Externalizar esse valor
   para uma variável de ambiente tornaria o teste mais frágil sem nenhum ganho de
   segurança.

**Conclusão:** a regra `B106` é válida como alerta genérico, mas não se aplica a
código de teste. Os achados foram documentados e aceitos, sem alteração no código.
Optou-se por **não** inserir marcações `# nosec`, para que o relatório permaneça
fiel à saída real da ferramenta.

---

## 5. Correções realizadas

### Achado 1 — Atualização do Django (P1)

**Problema:** a versão 5.2.9 do Django possui 26 vulnerabilidades conhecidas
catalogadas na base PyPI Advisory. Entre as correções exigidas pelos avisos estavam
as versões 5.2.12, 5.2.15, 5.2.16 e 5.2.17 — ou seja, a 5.2.17 era o piso mínimo
para resolver todos os casos.

**Ação:** atualização para **Django 5.2.20**, a versão mais recente da série 5.2 LTS.

```diff
- Django==5.2.9
+ Django==5.2.20
```

**Justificativa da escolha:** manteve-se a série 5.2 LTS, com suporte estendido até
abril de 2028, em vez de migrar para a 6.x. A atualização ocorre dentro da mesma
versão menor, contendo apenas correções, o que elimina o risco de quebra de
compatibilidade — hipótese confirmada pela suíte de testes.

**Verificação de regressão:** os 23 testes automatizados do projeto foram executados
após a atualização e passaram integralmente, confirmando que a correção não afetou o
funcionamento da aplicação.

### Achado 2 — Senhas em testes (P3)

Nenhuma ação de código. Classificado como falso positivo (seção 4).

---

## 6. Nova verificação (reteste)

Execução das ferramentas após as correções, no mesmo escopo:

| Ferramenta | Antes | Depois | Resultado |
| :--- | :-: | :-: | :--- |
| pip-audit | **26 vulnerabilidades** | **0** | ✅ Resolvido |
| Bandit (alta/média) | 0 | 0 | ✅ Mantido |
| Bandit (baixa) | 6 | 6 | ⚠️ Falsos positivos aceitos |
| `check --deploy` | 0 | 0 | ✅ Mantido |
| Testes automatizados | 23 OK | 23 OK | ✅ Sem regressão |

Saída do pip-audit após a correção:

```
No known vulnerabilities found
```

---

## 7. Riscos aceitos

| Risco | Justificativa |
| :--- | :--- |
| 6 achados `B106` de severidade baixa em arquivos de teste | Falsos positivos. Não há credencial real exposta e o código não vai para produção. Detalhado na seção 4. |

Nenhum risco de severidade média ou alta permaneceu em aberto ao final da análise.

---

## 8. Arquivos de evidência

| Arquivo | Conteúdo |
| :--- | :--- |
| `bandit_completo.json` | Saída bruta do Bandit, formato JSON |
| `bandit_completo.txt` | Saída do Bandit em texto legível |
| `pip_audit_inicial.json` | Saída bruta do pip-audit antes da correção |
| `pip_audit_final.json` | Saída bruta do pip-audit após a correção |
| `django_check_deploy_inicial.txt` | Saída do `check --deploy` |

---

## 9. Conclusão

A análise estática identificou **um risco real e relevante**: o uso de uma versão do
Django com vulnerabilidades conhecidas publicamente. O risco foi corrigido com a
atualização para a versão 5.2.20, e o reteste confirmou a eliminação completa dos 26
avisos, sem regressão funcional.

O código escrito pela equipe não apresentou nenhum achado de severidade média ou
alta. Os 6 achados de severidade baixa foram analisados individualmente e
classificados como falsos positivos, com justificativa técnica registrada.

A principal lição da análise foi que **dependências desatualizadas representam o
vetor de risco mais relevante** em um projeto deste porte: embora o código próprio
estivesse livre de problemas, uma única biblioteca desatualizada concentrava 26
vulnerabilidades. Isso reforça a necessidade de executar a verificação de
dependências de forma periódica, e não apenas uma vez ao final do desenvolvimento.
