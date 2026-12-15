# Planejamento do modelo de classificação e do teste adversarial

Projeto de Bloco - Instituto Infnet. Autor: Miguel Andrade.

## 1. Modelo

Vou começar com Regressão Logística (`LogisticRegression` do scikit-learn) e comparar com um SVM linear (`LinearSVC`) por validação cruzada.

O problema (seção 12 do `eda/eda_tp3.ipynb`) é classificação multiclasse com 5 intenções: `Technical issue`, `Billing inquiry`, `Cancellation request`, `Refund request` e `Product inquiry`. A regressão logística multinomial devolve uma probabilidade por classe, que dá para usar como `confidence` na API (hoje simulado em `fastapi/routes/predict.py`).

Outros motivos para a escolha:
- treina e infere rápido, e o dataset é pequeno (3.000 tickets);
- funciona bem com os vetores esparsos e grandes que saem do `CountVectorizer`;
- os coeficientes por classe mostram quais palavras pesam em cada intenção, o que ajuda na análise adversarial do TP4/TP5.

O SVM linear entra como alternativa. A comparação será por acurácia e F1 macro; como as classes são bem balanceadas (seção 12.3 da EDA), a acurácia já é uma boa métrica.

## 2. Representação do texto

Uso `CountVectorizer`, como pede o enunciado: cada descrição vira um vetor de contagem de palavras. É simples e rápido, e as descrições são curtas (cerca de 19 a 20 palavras em média, seção 11 da EDA).

Parâmetros a ajustar no TP4: `ngram_range` (unigramas e bigramas, para pegar coisas como "não funciona"), `max_features` e `stop_words`.

## 3. Alvo do teste adversarial (TP4/TP5)

```
ALVO_PENTEST_ADVERSARIAL = "A DEFINIR - ainda sem colega/grupo pareado"
```

Ainda não existe um colega ou grupo definido para o pentest cruzado. Quando o pareamento for definido, é só trocar o valor acima pela URL da API do colega e passar a URL desta API (ex.: `http://<host>:8010`) para ele.

Nenhum teste adversarial deve ser feito contra um alvo antes de a autorização das duas partes estar registrada aqui.
