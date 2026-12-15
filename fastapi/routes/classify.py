from datetime import datetime, timezone
from pathlib import Path
from functools import lru_cache

import joblib
from fastapi import APIRouter, Depends, HTTPException, status

from models.schemas import ClassifyRequest, ClassifyResponse, User
from security.auth import get_token_user

router = APIRouter(tags=["Machine Learning Classification"])

# Pipeline TfidfVectorizer + LogisticRegression, treinado no TP4
# (classificação de intenções) e salvo com joblib.
MODEL_PATH = Path(__file__).resolve().parent.parent / "model" / "intent_classifier.joblib"


@lru_cache(maxsize=1)
def get_model():
    """Carrega o modelo uma vez só (lru_cache)."""
    if not MODEL_PATH.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Modelo não encontrado em {MODEL_PATH}. "
                "Copie o modelo treinado do TP4 para fastapi/model/intent_classifier.joblib."
            ),
        )
    return joblib.load(MODEL_PATH)


@router.post(
    "/classify",
    response_model=ClassifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Classificar a intenção de um ticket (modelo treinado)",
    description=(
        "Exige JWT (Authorization: Bearer <token>). Recebe o texto de um ticket e devolve a "
        "intenção prevista pelo pipeline TF-IDF + LogisticRegression, com a probabilidade."
    ),
)
async def classify_ticket_intent(
    request: ClassifyRequest,
    current_user: User = Depends(get_token_user),
):
    model = get_model()

    proba = model.predict_proba([request.text])[0]
    classes = model.classes_
    all_probabilities = {cls: float(p) for cls, p in zip(classes, proba)}

    best_idx = proba.argmax()
    intent = str(classes[best_idx])
    probability = float(proba[best_idx])

    return ClassifyResponse(
        input_text=request.text,
        intent=intent,
        probability=probability,
        all_probabilities=all_probabilities,
        timestamp=datetime.now(timezone.utc),
    )
