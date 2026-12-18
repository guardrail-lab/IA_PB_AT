<br><br><br><br><br><br><br><br><br>

<div style="text-align: center;">
  <h3>INSTITUTO INFNET</h3>
</div>

<br><br><br><br><br><br><br><br>

<div style="text-align: center;">
  <h2>PROJETO DE BLOCO</h2>
  <h3>Análise e Segurança de Agentes de IA</h3>
  <h3>Coletânea Final (TP1 a TP5)</h3>
</div>

<br><br><br><br><br><br><br><br>

<div style="text-align: right; padding-left: 50%;">
  <p>Trabalho apresentado à disciplina de Projeto de Bloco como requisito para composição de nota, consolidando os Testes de Performance 1 a 5.</p>
  <p><b>Alunos:</b> Miguel Andrade Wiest de São Pedro, Lucas Garcia</p>
  <p><b>Professor:</b> Tiago Xavier</p>
</div>

<br><br><br><br><br><br><br><br>

<div style="text-align: center;">
  <p>Rio de Janeiro - RJ</p>
  <p>2026</p>
</div>

<div style="page-break-after: always;"></div>

# Visão geral do projeto

Sistema de atendimento ao cliente com IA: uma API FastAPI que classifica a intenção de
tickets de suporte (dataset Customer Support Ticket Dataset) com um pipeline TF-IDF +
Regressão Logística, exposta via autenticação JWT, consumida por um agente construído com o
OpenAI Agents SDK, e auditada de ponta a ponta com um pentest completo contra o próprio
sistema (graybox, sem colega de turma disponível para o cenário adversarial).

**Repositório (código completo, histórico de commits, notebooks executados, evidências de
pentest):** https://github.com/guardrail-lab/IA_PB_AT

Esta coletânea resume o que cada Teste de Performance entregou e aponta, para cada um, onde
está o artefato correspondente no repositório. O código, os notebooks e as evidências não são
reproduzidos aqui por extenso (seriam centenas de páginas) — eles estão versionados e
executáveis no link acima.

<div style="page-break-after: always;"></div>

# TP1 — Exploração de dados e segurança por design

## Dataset e EDA

Dataset: *Customer Support Ticket Dataset* (3.000 tickets, 5 classes de intenção balanceadas:
`Technical issue`, `Billing inquiry`, `Cancellation request`, `Refund request`,
`Product inquiry`). Análise exploratória completa em `eda/eda_tp3.ipynb`, seções 1 a 9:
documentação do dataset, inspeção de tipos, qualidade dos dados, limpeza, análise univariada e
três hipóteses de negócio levantadas e testadas sobre o comportamento dos tickets.

## Segurança por design (DFD e matriz CIA)

Diagrama de fluxo de dados em `others/DFD.png` (fonte editável `others/DFD.drawio`),
identificando três zonas de confiança:

1. zona pública, não confiável (clientes e requisições externas);
2. zona protegida por JWT (núcleo da API);
3. acesso ao SQLite: todo acesso a um ticket passa pela checagem de dono, mesmo com JWT válido.

Matriz de Confidencialidade/Integridade/Disponibilidade por componente em `others/CIA.csv`,
cobrindo cliente/admin, `GET /health`, `POST /auth/token`, `POST /predict`, o emissor/validador
de JWT, o armazenamento de usuários e o classificador mock inicial — cada um com justificativa
própria de nível de risco (ex.: `POST /auth/token` marcado como Confidencialidade Alta por
lidar diretamente com credenciais).

<div style="page-break-after: always;"></div>

# TP2 — API inicial e scan de segurança (OWASP ZAP)

Com a API FastAPI inicial no ar (`GET /health`, `POST /auth/token`, `POST /predict` com
classificação simulada por palavra-chave em `fastapi/routes/predict.py`), foi executado um
scan passivo com OWASP ZAP (`zap-baseline.py`, via Docker, sem ataque ativo):

- 1ª rodada: 61 checagens `PASS`, 1 `WARN` (Low) — ausência do header
  `X-Content-Type-Options: nosniff`.
- Correção aplicada: middleware `add_security_headers` em `fastapi/main.py`.
- 2ª rodada: 62 checagens `PASS`, 0 alertas.

Nenhum achado Medium ou High nas duas rodadas. Relatórios completos (`zap_report_run1.html`,
`zap_report_run2.html`) e logs em `zap/`; resumo técnico em `zap/scan_passivo_zap_TP3.md`.

<div style="page-break-after: always;"></div>

# TP3 — API com autenticação JWT e SQLite

A base de usuários fixa em código foi substituída por SQLite (`fastapi/sqlite_database.py`,
`fastapi/sqlite_populate.py`), com quatro usuários de teste e tickets de donos diferentes,
viabilizando o teste de BOLA (`GET /tickets/{id}` só devolve o ticket se o token pertencer ao
dono). Autenticação por JWT com senha em bcrypt (`fastapi/security/auth.py`), schemas Pydantic
de entrada com `extra="forbid"` (bloqueia mass assignment por padrão), rate limiting no login
(`fastapi/rate_limit.py`, 5 requisições/minuto por IP) e suíte de testes automatizados
(`tests/test_api.py`, `tests/test_security_tp3.py`) rodando em CI a cada push
(`.github/workflows/ci.yml`). Entrega formal: `Miguel_Andrade_PB_TP3.md` / `.pdf`.

Planejamento do modelo de classificação e do cenário de pentest (decisão de testar a própria
API por falta de um grupo adversarial disponível) documentado em `others/planejamento_tp3.md`.

<div style="page-break-after: always;"></div>

# TP4 — Classificador de intenções e primeiro agente de IA

## Classificador real

Pipeline `TfidfVectorizer` + `LogisticRegression` treinado sobre o dataset (notebook
`eda/classificacao_intencoes_tp4.ipynb`), substituindo a classificação mockada por uma real,
exposta em `POST /classify` (`fastapi/routes/classify.py`): carrega o modelo salvo
(`fastapi/model/intent_classifier.joblib`) uma única vez (`lru_cache`) e devolve a intenção
prevista com a probabilidade de cada uma das 5 classes.

## Agente inicial

Primeira versão do agente com OpenAI Agents SDK (evoluída no TP5), chamando `/classify` como
ferramenta. Primeira rodada de pentest (reconhecimento, JWT, BOLA/BFLA/IDOR, fuzzing) já
iniciada nesta etapa — consolidada e expandida no relatório final do TP5.

<div style="page-break-after: always;"></div>

# TP5 — Ferramenta customizada, configuração do agente e pentest completo

## Agente

- `@function_tool classificar_intencao_ticket` (`agente/agente_classificador.py`): chama
  `POST /classify` via `requests` (chamada de rede real), com input tipado.
- `SQLiteSession` por usuário (`agente/session.db`): memória persistente e isolada entre
  conversas, demonstrada reabrindo o processo.
- Configuração comparada lado a lado de três agentes idênticos (padrão, `tool_use_behavior=
  "stop_on_first_tool"` e `tool_choice="classificar_intencao_ticket"` forçado), evidência em
  `agente/demonstracoes/demonstracao_diferentes_ferramentas.png`.

## Pentest completo (`pentest/relatorio-final.md`, 857 linhas)

Decisão documentada: sem grupo adversarial combinado e com autorização por escrito, o pentest
foi executado contra a própria API (graybox: apenas IP do host, `/docs` e duas contas de
teste). Cobertura: reconhecimento ativo (Nmap, Kiterunner, Gobuster, Wfuzz), ataques a JWT
(None Attack, Algorithm Confusion, crack HS256 por wordlist), BOLA/BFLA/IDOR, fuzzing de
parâmetros, SQL injection (SQLmap `--level=2 --risk=2`), NoSQL e GraphQL injection, XSS
refletido, mass assignment e rate limiting.

**Achados confirmados:**
1. Enumeração de tickets pela diferença entre respostas 403 (existe, de outro dono) e 404
   (não existe) em `GET /tickets/{id}` — CVSS 4.5.
2. XSS refletido: `/predict` e `/classify` ecoam nomes de campos inválidos do corpo da
   requisição na mensagem de erro de validação, sem sanitização — CVSS 3.0.

**Sem sucesso (testado e documentado, não achado):** SQL injection, NoSQL injection, BOLA de
leitura, BFLA, JWT None Attack, Algorithm Confusion, mass assignment — a API nega todos
corretamente (evidências completas em `pentest/evidencias/`).

A seção "Análise crítica do próprio relatório e melhorias" cumpre o papel de revisão de causa
raiz (normalmente feita sobre o relatório de um colega): para cada achado, aponta a linha de
código ou decisão de design responsável e a correção específica — não genérica.

## Correção aplicada após a entrega do TP5

CORS liberava qualquer origem com `allow_credentials=True` (combinação insegura, rejeitada por
navegadores modernos), identificado como pendência conhecida. Corrigido para uma allowlist
explícita via variável de ambiente `ALLOWED_ORIGINS`, com métodos e headers HTTP restritos ao
necessário (`fastapi/main.py`). A suíte de 12 testes automatizados continua passando e o CI
permanece verde após a correção.

<div style="page-break-after: always;"></div>

# Conclusão

Ao longo dos cinco Testes de Performance, o projeto evoluiu de uma API com classificação
simulada e sem persistência (TP1/TP2) para um sistema completo: modelo de machine learning
real treinado sobre dados de tickets de suporte, autenticação JWT com banco SQLite, um agente
de IA que consome a API como ferramenta com controle explícito de comportamento
(`tool_use_behavior`, `tool_choice`) e memória persistente por usuário, e uma auditoria de
segurança de ponta a ponta — cobrindo reconhecimento, autenticação, autorização, injeção e
configuração — com dois achados reais corrigíveis e uma análise honesta de causa raiz para
cada um.

A principal limitação declarada em todas as etapas é a ausência de um grupo adversarial real
para o cenário de pentest cruzado pedido no enunciado; essa decisão foi tomada de forma
transparente e documentada em `others/planejamento_tp3.md` e no próprio relatório de pentest,
substituindo a dinâmica entre grupos por um teste graybox rigoroso contra o próprio sistema.

**Repositório completo:** https://github.com/guardrail-lab/IA_PB_AT
