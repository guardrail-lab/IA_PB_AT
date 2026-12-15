"""
Agente de triagem de tickets com o OpenAI Agents SDK.

- Agent: assistente de triagem, com o prompt em INSTRUCOES_AGENTE.
- classificar_intencao_ticket: ferramenta (@function_tool) que chama o POST /classify da API,
  autenticando com JWT.
- Runner.run: roda a pergunta, o agente decide chamar a ferramenta e responde.

Sem OPENAI_API_KEY e sem o pacote `openai-agents` (não tenho nenhum dos dois), a conversa de
3 turnos não roda de verdade: o script só imprime um exemplo do formato de saída. A chamada à
API está em `_chamar_classify`, que dá para testar sem o SDK e sem LLM
(ver testar_ferramenta_isolada.py).
"""

import asyncio
import os

import requests
from dotenv import load_dotenv

load_dotenv()

try:
    from agents import Agent, Runner, function_tool

    AGENTS_SDK_DISPONIVEL = True
except ImportError:
    AGENTS_SDK_DISPONIVEL = False

    def function_tool(func):  # sem o SDK, o decorador não faz nada
        return func


API_BASE_URL = os.getenv("CLASSIFIER_API_BASE_URL", "http://127.0.0.1:8089")
API_USERNAME = os.getenv("CLASSIFIER_API_USERNAME", "admin")
API_PASSWORD = os.getenv("CLASSIFIER_API_PASSWORD", "AdminInfnet2026!")


def _obter_token(base_url: str = API_BASE_URL) -> str:
    """Faz login na API e devolve o token JWT."""
    resp = requests.post(
        f"{base_url}/auth/token",
        data={"username": API_USERNAME, "password": API_PASSWORD},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def _chamar_classify(texto: str, base_url: str = API_BASE_URL) -> dict:
    """Pega um token e chama POST /classify. Separada da tool para testar sem o SDK."""
    token = _obter_token(base_url)
    resp = requests.post(
        f"{base_url}/classify",
        headers={"Authorization": f"Bearer {token}"},
        json={"text": texto},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@function_tool
def classificar_intencao_ticket(texto_do_ticket: str) -> dict:
    """
    Classifica a intenção de um ticket de suporte usando o modelo treinado (POST /classify).

    Args:
        texto_do_ticket: texto do ticket ou da mensagem do cliente.

    Returns:
        dict com intent, probability e all_probabilities.
    """
    return _chamar_classify(texto_do_ticket)


INSTRUCOES_AGENTE = (
    "Você é um assistente de triagem de atendimento ao cliente da NeoStream. "
    "Quando o usuário descrever um problema ou dúvida de um cliente, use a ferramenta "
    "classificar_intencao_ticket para descobrir a intenção real do ticket (classes possíveis: "
    "Technical issue, Billing inquiry, Cancellation request, Refund request, Product inquiry) "
    "e explique ao time de atendimento, em português, qual é a intenção prevista, a "
    "probabilidade de confiança do modelo e uma recomendação curta de próximo passo. "
    "Nunca invente uma intenção sem chamar a ferramenta."
)

PERGUNTAS_DEMO = [
    "Um cliente escreveu: 'Meu app trava toda vez que tento fazer login, aparece erro 500.' Qual a intenção desse ticket?",
    "Agora o mesmo cliente respondeu: 'Além disso, quero cancelar minha assinatura porque já tentei de tudo.' O que você recomenda?",
    "Um segundo cliente mandou: 'Fui cobrado duas vezes no cartão este mês, quero reembolso da cobrança duplicada.' Classifique e sugira a ação do time financeiro.",
]

PLACEHOLDER_CONVERSA_3_TURNOS = """
[EXEMPLO - formato esperado da saída quando houver OPENAI_API_KEY e o pacote openai-agents.
Escrito à mão, não é uma execução real do LLM.]

Turno 1
Usuário: Um cliente escreveu: 'Meu app trava toda vez que tento fazer login, aparece erro 500.' Qual a intenção desse ticket?
[Agente chama classificar_intencao_ticket("Meu app trava toda vez que tento fazer login, aparece erro 500.")]
[Tool retorna: {"intent": "Technical issue", "probability": 0.8x, "all_probabilities": {...}}]
Agente: A intenção prevista é "Technical issue" com cerca de 8x% de confiança. Recomendo
encaminhar para o time técnico e pedir logs do app/versão do SO do cliente.

Turno 2
Usuário: Agora o mesmo cliente respondeu: 'Além disso, quero cancelar minha assinatura porque já tentei de tudo.' O que você recomenda?
[Agente chama classificar_intencao_ticket("Além disso, quero cancelar minha assinatura porque já tentei de tudo.")]
[Tool retorna: {"intent": "Cancellation request", "probability": 0.8x, ...}]
Agente: Agora a intenção mudou para "Cancellation request". Recomendo acionar o time de
retenção antes de processar o cancelamento, oferecendo suporte técnico prioritário.

Turno 3
Usuário: Um segundo cliente mandou: 'Fui cobrado duas vezes no cartão este mês, quero reembolso da cobrança duplicada.' Classifique e sugira a ação do time financeiro.
[Agente chama classificar_intencao_ticket("Fui cobrado duas vezes no cartão este mês, quero reembolso da cobrança duplicada.")]
[Tool retorna: {"intent": "Refund request", "probability": 0.8x, ...}]
Agente: Intenção prevista: "Refund request". Recomendo que o time financeiro verifique a
cobrança duplicada no gateway de pagamento e processe o estorno em até 5 dias úteis.
"""


async def demonstrar_conversa_tres_turnos():
    """Roda a conversa de 3 turnos, ou mostra o exemplo de saída se faltar chave/SDK."""
    if not AGENTS_SDK_DISPONIVEL or not os.getenv("OPENAI_API_KEY"):
        print(
            "[PENDENTE] Para rodar o agente é preciso instalar `openai-agents` e definir "
            "OPENAI_API_KEY. Mostrando só o exemplo do formato de saída:"
        )
        print(PLACEHOLDER_CONVERSA_3_TURNOS)
        return

    agente = Agent(
        name="AgenteTriagemNeoStream",
        instructions=INSTRUCOES_AGENTE,
        tools=[classificar_intencao_ticket],
    )

    for pergunta in PERGUNTAS_DEMO:
        resultado = await Runner.run(agente, pergunta)
        print(f"Usuário: {pergunta}")
        print(f"Agente: {resultado.final_output}\n")


if __name__ == "__main__":
    asyncio.run(demonstrar_conversa_tres_turnos())
