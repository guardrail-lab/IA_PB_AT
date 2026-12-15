# Scan passivo com OWASP ZAP - TP3

## Como foi feito

- Ferramenta: OWASP ZAP (`zaproxy/zap-stable`) via Docker, com o `zap-baseline.py`, que faz spider e análise passiva, sem ataque ativo.
- Alvo: API local em `http://127.0.0.1:8010` (`http://host.docker.internal:8010` dentro do container, no Docker Desktop do Windows).
- Comando:
  ```bash
  docker run --rm -v "<pasta_zap>":/zap/wrk/:rw zaproxy/zap-stable zap-baseline.py \
    -t http://host.docker.internal:8010 \
    -r zap_report_run1.html \
    -I
  ```
  O `-I` evita código de saída de erro quando há alertas WARN; a severidade foi analisada à mão abaixo.
- O spider só alcançou as rotas públicas: `/`, `/docs` e `/openapi.json`. O scan não usou credenciais, então `/predict`, `/tickets/{id}` e `/auth/me` não foram testadas com autenticação. O teste ativo das regras de negócio fica para o TP4/TP5.

## 1ª rodada (`zap_report_run1.html`)

```
Total of 3 URLs
FAIL-NEW: 0   FAIL-INPROG: 0   WARN-NEW: 1   WARN-INPROG: 0   INFO: 0   IGNORE: 0   PASS: 61
```

| Finding | Severidade | Instâncias |
|---|---|---|
| X-Content-Type-Options Header Missing (10021) | Low | 1 |

Não houve nenhum finding Medium ou High.

## O finding Low

- O que é: as respostas não tinham o header `X-Content-Type-Options: nosniff`.
- Por que importa: sem ele, alguns navegadores tentam adivinhar o tipo do conteúdo em vez de respeitar o `Content-Type`, e uma resposta JSON poderia ser interpretada como HTML ou script.
- Correção: middleware em `fastapi/main.py` (`add_security_headers`) que coloca o header em todas as respostas. Mesmo sem ser Medium ou High, corrigi.
- Validação: a 2ª rodada (`zap_report_run2.html`), com a API reiniciada, e o `curl -I http://127.0.0.1:8010/health` mostrando `x-content-type-options: nosniff`.

```
Total of 3 URLs
PASS: X-Content-Type-Options Header Missing [10021]   <- antes era WARN-NEW
FAIL-NEW: 0   FAIL-INPROG: 0   WARN-NEW: 0   WARN-INPROG: 0   INFO: 0   IGNORE: 0   PASS: 62
```

Os logs completos estão em `zap/run1_full.log` e `zap/run2_full.log`.

## Conclusão

Nenhum finding Medium ou High. O único alerta (Low) foi corrigido e a 2ª rodada fechou sem alertas.
