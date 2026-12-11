# Análises de segurança — Fast Traveller

Evidências das análises de segurança executadas sobre o projeto, conforme exigido na
Fase 2.

## Conteúdo

| Pasta / arquivo | Descrição |
| :--- | :--- |
| [`sast/relatorio_sast.md`](sast/relatorio_sast.md) | **Relatório da análise estática** — escopo, achados, priorização, falsos positivos, correções e reteste. |
| `sast/bandit_completo.json` | Saída bruta do Bandit (JSON). |
| `sast/bandit_completo.txt` | Saída do Bandit em texto. |
| `sast/pip_audit_inicial.json` | Saída do pip-audit **antes** das correções. |
| `sast/pip_audit_final.json` | Saída do pip-audit **depois** das correções. |
| `sast/django_check_deploy_inicial.txt` | Saída do `manage.py check --deploy`. |
| [`dast/relatorio_dast.md`](dast/relatorio_dast.md) | **Relatório da análise dinâmica** — escopo, autorização, achados, riscos aceitos e verificação. |
| `dast/nuclei_resultado.txt` | Saída do Nuclei em texto. |
| `dast/nuclei_resultado.json` | Saída bruta do Nuclei (JSONL). |
| `dast/nuclei_execucao.txt` | Métricas da execução do scan. |
| `dast/testes_manuais.txt` | Saída dos testes dinâmicos dirigidos. |

## Resumo dos resultados

### SAST — executado em 10/12/2026 (commit `bb2c4e0`)

| Ferramenta | Achados iniciais | Achados finais |
| :--- | :-: | :-: |
| Bandit (alta/média severidade) | 0 | 0 |
| Bandit (baixa severidade) | 6 | 6 (falsos positivos) |
| pip-audit | 26 | **0** |
| `check --deploy` | 0 | 0 |

**Principal correção:** atualização do Django 5.2.9 → 5.2.20, eliminando 26
vulnerabilidades conhecidas. Os 23 testes automatizados foram executados após a
mudança, sem regressão.

### DAST — executado em 11/12/2026

**Alvo:** https://fasttraveller.onrender.com (aplicação do próprio grupo)
**Ferramenta:** Nuclei 3.11.1 + testes manuais dirigidos

| Métrica | Valor |
| :--- | :-: |
| Templates executados | 11.734 |
| Requisições enviadas | 21.762 |
| Duração | 21 minutos |
| Achados críticos / altos / médios / baixos | **0** |
| Achados informativos | 20 |

Nenhuma vulnerabilidade explorável identificada. A aplicação foi aprovada em
controle de acesso vertical e horizontal (IDOR), XSS, injeção de SQL, CSRF,
atributos de cookie, enumeração de usuários e configuração de transporte.

Três riscos informativos foram **aceitos com justificativa**: ausência de
Content-Security-Policy, cabeçalhos complementares de isolamento de origem e
identificação da pilha tecnológica pela hospedagem. Detalhamento na seção 5 do
relatório.

## Reproduzir as análises

```bash
pip install -r requirements-dev.txt

bandit -r . -x ./venv,./staticfiles -f txt
pip-audit -r requirements.txt
python manage.py check --deploy
```

Para a análise dinâmica (somente contra a aplicação do próprio grupo):

```bash
nuclei -u https://fasttraveller.onrender.com -rl 15 -c 10 -timeout 10
```
