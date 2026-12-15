"""
Testa a chamada da ferramenta do agente sem SDK e sem LLM: usa `_chamar_classify` (a mesma função
de `classificar_intencao_ticket`) direto contra a API, que precisa estar rodando
(uvicorn main:app --port 8089, dentro de fastapi/).

Uso:
    python agente/testar_ferramenta_isolada.py
"""

import sys

from agente_classificador import _chamar_classify, API_BASE_URL


def demo():
    casos = [
        ("Meu produto chegou com defeito e quero o dinheiro de volta.", "Refund request"),
        ("Não consigo fazer login, o app trava com erro 500.", "Technical issue"),
    ]

    for texto, intencao_esperada in casos:
        resultado = _chamar_classify(texto)

        assert "intent" in resultado, f"resposta sem campo 'intent': {resultado}"
        assert "probability" in resultado, f"resposta sem campo 'probability': {resultado}"
        assert "all_probabilities" in resultado, f"resposta sem campo 'all_probabilities': {resultado}"
        assert isinstance(resultado["probability"], float)
        assert 0.0 <= resultado["probability"] <= 1.0
        assert isinstance(resultado["all_probabilities"], dict)
        assert len(resultado["all_probabilities"]) == 5, "esperadas 5 classes de intenção"

        print(f"texto={texto!r}")
        print(f"  -> intent={resultado['intent']!r} probability={resultado['probability']:.4f}")
        print(f"  -> esperado aproximadamente: {intencao_esperada!r}")

    print("\nOK: lógica da function_tool (_chamar_classify) testada com sucesso contra a API real.")


if __name__ == "__main__":
    try:
        demo()
    except Exception as exc:  # noqa: BLE001
        print(f"FALHA no self-check: {exc}")
        print(f"Confirme que a API está rodando em {API_BASE_URL} (uvicorn main:app, a partir de fastapi/).")
        sys.exit(1)
