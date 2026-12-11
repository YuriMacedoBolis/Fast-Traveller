# Relatório DAST — Fast Traveller

Análise dinâmica de segurança executada contra a aplicação em funcionamento.

---

## 1. Identificação da análise

| Item | Valor |
| :--- | :--- |
| Projeto | Fast Traveller |
| **Alvo** | **https://fasttraveller.onrender.com** |
| Propriedade do alvo | Aplicação do próprio grupo, hospedada em conta própria no Render |
| Commit em produção | `e6ca987` |
| Branch | `main` |
| Data da execução | 11/12/2026 |
| Responsável | Yuri Macedo Bolis |

### Autorização e escopo

O teste foi realizado **exclusivamente contra a aplicação do próprio grupo**, em
infraestrutura contratada pelo grupo, conforme a regra ética da disciplina. Nenhum
sistema de terceiros foi testado.

Ficaram **fora do escopo**:

* A infraestrutura do Render e da Cloudflare (provedores de hospedagem e CDN);
* O banco de dados gerenciado do Supabase;
* A API externa da Geoapify.

Estes são serviços de terceiros, e testá-los violaria tanto a regra da disciplina
quanto os termos de uso dos provedores.

### Ferramentas utilizadas

| Ferramenta | Versão | Finalidade |
| :--- | :--- | :--- |
| Nuclei | 3.11.1 | Varredura automatizada com templates da comunidade |
| Testes manuais | — | Verificações dirigidas de lógica de negócio e controle de acesso |

**Justificativa da escolha do Nuclei.** A especificação cita o OWASP ZAP como
exemplo, permitindo que o grupo selecione ferramentas compatíveis com sua solução
desde que documente o processo. O Nuclei foi escolhido por ser um scanner de
vulnerabilidades amplamente adotado, distribuído como binário único, sem exigir
Java nem Docker — ambos ausentes na máquina de desenvolvimento utilizada.

A varredura automatizada foi complementada por **testes manuais dirigidos**, porque
scanners genéricos não avaliam regras de negócio: nenhum template detecta se um
usuário consegue abrir a viagem de outro. Essa parte exige teste específico.

### Configuração da execução

```bash
nuclei -u https://fasttraveller.onrender.com \
       -rl 15 -c 10 -timeout 10 \
       -o nuclei_resultado.txt -jsonl-export nuclei_resultado.json
```

O limite de 15 requisições por segundo foi aplicado deliberadamente para não
sobrecarregar a instância, que opera em plano gratuito.

---

## 2. Testes manuais dirigidos

Evidência bruta em `testes_manuais.txt`.

### 2.1 Cabeçalhos de segurança

| Cabeçalho | Valor observado | Avaliação |
| :--- | :--- | :---: |
| `strict-transport-security` | `max-age=31536000; includeSubDomains; preload` | ✅ |
| `x-content-type-options` | `nosniff` | ✅ |
| `x-frame-options` | `DENY` | ✅ |
| `referrer-policy` | `same-origin` | ✅ |
| `cross-origin-opener-policy` | `same-origin` | ✅ |
| `content-security-policy` | **ausente** | ⚠️ |

### 2.2 Transporte

Requisição em HTTP simples retorna **301** para a versão HTTPS. Não há conteúdo
servido sem criptografia.

### 2.3 Exposição de informação

A página de erro 404 não revela *stack trace*, caminho de arquivos, versão do
framework nem configurações. Confirma `DEBUG=False` em produção. O cabeçalho
`X-Powered-By` está ausente.

### 2.4 Controle de acesso vertical

| Rota | Sem autenticação | Resultado |
| :--- | :---: | :--- |
| `/viagens/` | 302 | Redireciona ao login |
| `/viagens/1/` | 302 | Redireciona ao login |
| `/viagens/nova/` | 302 | Redireciona ao login |
| `/viagens/1/relatorio/` | 302 | Redireciona ao login |
| `/api/v1/viagens/` | 403 | Nega acesso |

### 2.5 Controle de acesso horizontal (IDOR)

Teste mais relevante da análise. Autenticado como usuário A, foi solicitada uma
viagem pertencente ao usuário B:

| Tentativa | Resultado |
| :--- | :--- |
| `GET /viagens/3/` (viagem de outro usuário) | **404** |
| `GET /api/v1/viagens/3/` (mesma tentativa pela API) | **404** |

A resposta é **404 e não 403** por decisão de projeto: o 403 confirmaria que aquele
registro existe, permitindo enumerar os identificadores de viagens de outros
usuários. O `404` não revela nada. Isso é garantido na consulta, que filtra por
identificador **e** por usuário simultaneamente.

### 2.6 Injeção

| Teste | Payload | Resultado |
| :--- | :--- | :--- |
| XSS refletido | `<script>alert(1)</script>` | Escapado para `&lt;script&gt;` |
| SQL em campo texto | `' OR '1'='1` | 200, sem erro de banco |
| SQL em campo numérico | `1; DROP TABLE viagens;--` | Requisição rejeitada |

O escape de HTML é automático no sistema de templates do Django, e as consultas são
parametrizadas pelo ORM. Não há concatenação de SQL em nenhum ponto do código.

### 2.7 Sessão e CSRF

| Verificação | Resultado |
| :--- | :--- |
| `POST /login/` sem token CSRF | **403** |
| Cookie `sessionid` com `Secure` | Sim |
| Cookie `sessionid` com `HttpOnly` | Sim |
| Cookie `csrftoken` com `Secure` e `SameSite=Lax` | Sim |

`HttpOnly` impede que JavaScript leia o cookie de sessão, limitando o impacto de um
eventual XSS. `Secure` impede o envio em conexões não criptografadas.

### 2.8 Enumeração de usuários

A tentativa de login com usuário existente e com usuário inexistente retorna a
**mesma mensagem genérica**. Não é possível descobrir quais contas existem a partir
das respostas da tela de login.

### 2.9 Métodos HTTP

| Método | Resposta |
| :--- | :---: |
| TRACE | 405 |
| PUT | 403 |
| DELETE | 403 |

O método TRACE está desabilitado, afastando ataques de *Cross-Site Tracing*.

---

## 3. Varredura automatizada (Nuclei)

### Métricas da execução

| Métrica | Valor |
| :--- | :--- |
| Templates executados | **11.734** |
| Requisições enviadas | **21.762** |
| Duração | **21 minutos** |
| Taxa aplicada | 16 req/s |
| Achados | **20** |

### Achados por severidade

| Severidade | Quantidade |
| :--- | :-: |
| Crítica | **0** |
| Alta | **0** |
| Média | **0** |
| Baixa | **0** |
| **Informativa** | **20** |

Nenhuma vulnerabilidade explorável foi identificada. Os 20 achados são de natureza
informativa: identificam tecnologias, confirmam configurações de TLS ou apontam
cabeçalhos opcionais ausentes.

### Classificação dos achados

#### a) Identificação de tecnologia (8 achados)

`tech-detect:cloudflare`, `tech-detect:google-font-api`, `gunicorn-detect`,
`waf-detect:cloudflare`, `waf-detect:apachegeneric`, `dns-saas-service-detection`,
`wildcard-dns-detect`, `options-method`.

**Análise:** revelam que a aplicação usa Gunicorn, está atrás da Cloudflare e
hospedada no Render. São características inerentes à hospedagem contratada e não
podem ser alteradas pelo grupo. O risco é limitado a *fingerprinting* — reconhecer
a pilha tecnológica — o que por si só não permite nenhum ataque. Não há versão de
software exposta, que seria o dado realmente sensível.

#### b) Configuração de TLS (4 achados)

`tls-version` (TLS 1.2 e 1.3), `ssl-issuer` (Google Trust Services), `ssl-dns-names`
e `wildcard-tls`.

**Análise:** confirmam configuração **adequada**. A aplicação aceita apenas TLS 1.2
e 1.3 — protocolos obsoletos como SSLv3 e TLS 1.0 estão desabilitados — e o
certificado é emitido por autoridade confiável. O certificado curinga
(`*.onrender.com`) é do provedor de hospedagem.

#### c) Cabeçalhos HTTP opcionais ausentes (5 achados)

`content-security-policy`, `permissions-policy`, `cross-origin-embedder-policy`,
`cross-origin-resource-policy` e `x-permitted-cross-domain-policies`.

**Análise:** são cabeçalhos de *defesa em profundidade*. Os cabeçalhos
essenciais — HSTS, `X-Frame-Options`, `X-Content-Type-Options` e `Referrer-Policy` —
**estão todos presentes**, conforme verificado na seção 2.1. Tratados na seção 5.

#### d) Subresource Integrity ausente (1 achado)

`missing-sri` na folha de estilos do Google Fonts.

**Análise:** o atributo `integrity` permitiria ao navegador verificar que o arquivo
recebido do Google Fonts não foi adulterado. Trata-se de um recurso de terceiro
confiável, carregado sobre HTTPS, e que afeta apenas tipografia — não há execução de
JavaScript envolvida.

#### e) Documentação da API exposta (1 achado)

`swagger-api` em `/api/docs/`.

**Análise:** **falso positivo neste contexto.** O template sinaliza documentação de
API acessível publicamente como possível exposição indevida. Neste projeto, a
exposição é **intencional e obrigatória**: a especificação exige que a API seja
"testável por um terceiro sem conhecimento prévio do código". A documentação revela
apenas a estrutura dos endpoints — todos protegidos por autenticação, conforme
comprovado na seção 2.4.

---

## 4. Consolidação dos resultados

| Categoria | Resultado |
| :--- | :--- |
| Vulnerabilidades críticas / altas / médias / baixas | **0** |
| Controle de acesso vertical | Aprovado |
| Controle de acesso horizontal (IDOR) | Aprovado |
| XSS refletido | Aprovado |
| Injeção de SQL | Aprovado |
| Proteção CSRF | Aprovado |
| Atributos de cookie | Aprovado |
| Enumeração de usuários | Aprovado |
| Exposição de informação / DEBUG | Aprovado |
| Transporte (HTTPS, HSTS, TLS) | Aprovado |
| Cabeçalhos complementares | Risco aceito (seção 5) |

### Correções aplicadas

Nenhuma correção foi necessária: a varredura não identificou vulnerabilidade
explorável, e os testes manuais dirigidos não encontraram falha de controle de
acesso ou de validação.

Vale registrar que as proteções verificadas aqui **não são acidentais**. Elas
decorrem de decisões tomadas durante a implementação e já documentadas na Fase 1:
filtragem de toda consulta por usuário autenticado, uso exclusivo do ORM sem
concatenação de SQL, escape automático nos templates e o bloco de configurações de
produção do `core/settings.py`, que ativa HSTS, redirecionamento HTTPS e os
atributos `Secure` e `HttpOnly` nos cookies.

---

## 5. Riscos aceitos

### R1 — Ausência de Content-Security-Policy

| Campo | Descrição |
| :--- | :--- |
| **Severidade** | Informativa |
| **Decisão** | Risco aceito |

**O que é.** O CSP é um cabeçalho que instrui o navegador sobre quais origens podem
fornecer scripts, estilos e imagens. Funciona como barreira adicional caso um XSS
consiga ser injetado.

**Por que foi aceito.** O CSP é uma camada *secundária* de defesa contra XSS. A
camada primária — escape de saída — está funcionando: o teste da seção 2.6
comprovou que o payload é neutralizado. Além disso, a aplicação não aceita conteúdo
gerado por usuário em HTML, não permite upload de arquivos e não embute conteúdo de
terceiros além da fonte tipográfica.

Um CSP mal calibrado quebraria a interface do Swagger, que depende de scripts
inline, e o carregamento das fontes. Implementá-lo exigiria ajustar e revalidar
todas as telas — esforço desproporcional ao ganho marginal, considerando o prazo da
entrega e o fato de a defesa primária estar validada.

**Mitigações já presentes:** escape automático de saída, `X-Frame-Options: DENY`,
`X-Content-Type-Options: nosniff` e cookie de sessão com `HttpOnly`, que impede o
roubo da sessão mesmo na hipótese de um XSS.

**Encaminhamento:** registrado como melhoria futura no README.

### R2 — Cabeçalhos complementares de isolamento de origem

| Campo | Descrição |
| :--- | :--- |
| **Severidade** | Informativa |
| **Decisão** | Risco aceito |

Referente a `permissions-policy`, `cross-origin-embedder-policy`,
`cross-origin-resource-policy` e `x-permitted-cross-domain-policies`.

**Por que foi aceito.** Protegem contra cenários que não se aplicam a esta
aplicação: ela não usa APIs sensíveis do navegador (câmera, microfone,
geolocalização), não emprega isolamento por `SharedArrayBuffer` e não serve
conteúdo Flash ou Silverlight — tecnologias descontinuadas às quais o
`x-permitted-cross-domain-policies` se refere. O `cross-origin-opener-policy`, que é
o mais relevante do grupo, **já está presente** com valor `same-origin`.

### R3 — Identificação da pilha tecnológica

| Campo | Descrição |
| :--- | :--- |
| **Severidade** | Informativa |
| **Decisão** | Risco aceito — fora do controle do grupo |

Os cabeçalhos que revelam Gunicorn, Cloudflare e Render são definidos pela
plataforma de hospedagem e não são configuráveis no plano utilizado. Nenhuma
**versão** de software é exposta, que seria o dado aproveitável para busca de
exploits conhecidos.

---

## 6. Verificação posterior

Conforme o procedimento exigido, a etapa de verificação consistiu em:

| Verificação | Resultado |
| :--- | :--- |
| Nova execução dos testes manuais após o scan | Resultados idênticos |
| Aplicação permaneceu estável durante as 21.762 requisições | Sem indisponibilidade |
| `manage.py check --deploy` sobre o commit em produção | 0 problemas |
| Suíte de testes automatizados | 25 testes, todos aprovados |

Como nenhuma correção foi necessária, não houve alteração de código entre a análise
inicial e a verificação. A comparação inicial × final é, portanto, idêntica: zero
vulnerabilidades exploráveis antes e depois.

---

## 7. Arquivos de evidência

| Arquivo | Conteúdo |
| :--- | :--- |
| `nuclei_resultado.txt` | Saída do Nuclei em texto |
| `nuclei_resultado.json` | Saída bruta do Nuclei em JSONL |
| `nuclei_execucao.txt` | Métricas da execução |
| `testes_manuais.txt` | Saída dos testes dirigidos |

---

## 8. Conclusão

A análise dinâmica submeteu a aplicação a **11.734 templates automatizados e 11
baterias de testes manuais dirigidos**, totalizando mais de 21 mil requisições, sem
identificar nenhuma vulnerabilidade explorável.

O resultado mais relevante não veio do scanner, e sim dos testes manuais: a
verificação de **controle de acesso horizontal**. Nenhum template genérico conhece
as regras de negócio da aplicação a ponto de testar se um usuário consegue abrir a
viagem de outro. Esse teste precisou ser construído especificamente, e seu resultado
— **404 tanto na interface quanto na API** — confirma que o isolamento entre
usuários funciona.

A lição que a análise deixa é a complementaridade entre as duas abordagens. O SAST
encontrou o risco mais concreto de todo o projeto (uma dependência desatualizada com
26 vulnerabilidades conhecidas) sem executar uma linha sequer da aplicação. O DAST
confirmou que as proteções projetadas realmente funcionam quando o sistema está no
ar. Nenhuma das duas, isoladamente, teria dado o quadro completo.
