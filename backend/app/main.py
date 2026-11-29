from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, status
from sqlmodel import Session, select

from app import db
from app.ai_client import AIClientDep, AIServiceBadOutput, AIServiceUnavailable
from app.models import (
    Benefit,
    BenefitCreate,
    BenefitPublic,
    BenefitUpdate,
    FromTextRequest,
)
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_db_and_tables()
    with Session(db.engine) as session:
        seed_if_empty(session)
    yield
    db.engine.dispose()


app = FastAPI(title="Benefits API", lifespan=lifespan)


def save(session: Session, benefit: Benefit) -> Benefit:
    session.add(benefit)
    session.commit()
    session.refresh(benefit)
    return benefit


def get_or_404(session: Session, benefit_id: int) -> Benefit:
    benefit = session.get(Benefit, benefit_id)
    if benefit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Benefit not found")
    return benefit


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/benefits", response_model=list[BenefitPublic])
def list_benefits(
    session: db.SessionDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Benefit]:
    query = select(Benefit).order_by(Benefit.id).offset(offset).limit(limit)
    return list(session.exec(query).all())


@app.post(
    "/benefits", response_model=BenefitPublic, status_code=status.HTTP_201_CREATED
)
def create_benefit(body: BenefitCreate, session: db.SessionDep) -> Benefit:
    return save(session, Benefit.model_validate(body))


@app.get("/benefits/{benefit_id}", response_model=BenefitPublic)
def get_benefit(benefit_id: int, session: db.SessionDep) -> Benefit:
    return get_or_404(session, benefit_id)


@app.patch("/benefits/{benefit_id}", response_model=BenefitPublic)
def update_benefit(
    benefit_id: int, body: BenefitUpdate, session: db.SessionDep
) -> Benefit:
    benefit = get_or_404(session, benefit_id)
    benefit.sqlmodel_update(body.model_dump(exclude_unset=True, exclude_none=True))
    return save(session, benefit)


@app.delete("/benefits/{benefit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_benefit(benefit_id: int, session: db.SessionDep) -> None:
    session.delete(get_or_404(session, benefit_id))
    session.commit()


@app.post(
    "/benefits/from-text",
    response_model=BenefitPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_benefit_from_text(
    body: FromTextRequest, session: db.SessionDep, ai: AIClientDep
) -> Benefit:
    try:
        new_benefit = ai.extract_benefit(body.text)
    except AIServiceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service unavailable",
        ) from exc
    except AIServiceBadOutput as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI service returned invalid output",
        ) from exc
    return save(session, Benefit.model_validate(new_benefit))
