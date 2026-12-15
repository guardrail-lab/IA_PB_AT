from fastapi import APIRouter, Depends, HTTPException, status

from models.schemas import TicketOut, User
from security.auth import get_token_user
from sqlite_database import get_ticket_by_id

router = APIRouter(prefix="/tickets", tags=["Tickets"])


@router.get(
    "/{ticket_id}",
    response_model=TicketOut,
    status_code=status.HTTP_200_OK,
    summary="Consultar um ticket pelo ID",
    description="Exige JWT. Só o dono do ticket (`owner_username`) pode ler; para os outros retorna 403."
)
async def get_ticket(ticket_id: int, current_user: User = Depends(get_token_user)):
    row = get_ticket_by_id(ticket_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket não encontrado")

    if row["owner_username"] != current_user.username:
        # o ticket existe mas é de outro usuário: 403, sem devolver nada dele
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: este ticket pertence a outro usuário."
        )

    return TicketOut(
        id=row["id"],
        owner_username=row["owner_username"],
        subject=row["subject"],
        text=row["text"],
        intent=row["intent"],
    )
