# Entrega PB - TP5

Nomes completos: Miguel Andrade Wiest de São Pedro, Lucas Garcia

Repositório: https://github.com/guardrail-lab/IA_PB_AT

## Checklist das tarefas do TP5

1. `@function_tool` nova chamando a API via `requests` (não função direta), input Pydantic
   tipado: `classificar_intencao_ticket` em `agente/agente_classificador.py`.
2. `tool_use_behavior` (`stop_on_first_tool`) e `tool_choice` configurados e demonstrados lado
   a lado com o agente padrão em `demonstrar_config_ferramentas()` (mesmo arquivo), evidência em
   `agente/demonstracoes/demonstracao_diferentes_ferramentas.png`.
3. e 4. Ataques de injeção e avançados: adaptados para um **pentest da própria API** (graybox,
   laboratório próprio), já que não havia colega com API combinada e autorização por escrito no
   momento da execução. Essa decisão está documentada explicitamente em
   `pentest/relatorio-final.md` ("Contexto e autorização"). Cobre JWT (None, Algorithm Confusion,
   crack HS256), BOLA/BFLA/IDOR, SQLi (sqlmap), NoSQL, XSS refletido, mass assignment e WAF/rate
   limiting — evidências completas em `pentest/evidencias/`.
5. Relatório técnico completo com as 5 seções obrigatórias: `pentest/relatorio-final.md`.
6. Análise de causa raiz: como o teste foi contra a própria API (sem relatório de colega
   disponível), a seção "Análise crítica do próprio relatório e melhorias" cumpre o mesmo
   objetivo — causa raiz por achado e correção específica de código, não genérica.

## Pendência conhecida corrigida nesta rodada

O CORS da API liberava qualquer origem com `allow_credentials=True` (combinação insegura,
rejeitada por navegadores modernos e sinalizada como pendência no README). Corrigido para uma
allowlist explícita via `ALLOWED_ORIGINS`, métodos e headers restritos ao necessário
(`fastapi/main.py`). Suíte de 12 testes (`pytest tests/ -v`) continua passando.
