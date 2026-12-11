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
| `dast/` | Relatório da análise dinâmica (OWASP ZAP). |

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

### DAST

_Pendente de execução._

## Reproduzir as análises

```bash
pip install -r requirements-dev.txt

bandit -r . -x ./venv,./staticfiles -f txt
pip-audit -r requirements.txt
python manage.py check --deploy
```
