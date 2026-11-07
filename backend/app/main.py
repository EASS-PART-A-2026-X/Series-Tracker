from dataclasses import dataclass, field
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status

from app.models import BenefitCreate, BenefitPublic, BenefitUpdate


@dataclass
class BenefitStore:
    """A dict standing in for a database. Restart the server: data is gone."""

    rows: dict[int, BenefitPublic] = field(default_factory=dict)
    last_id: int = 0


store = BenefitStore()


def get_store() -> BenefitStore:
    return store


StoreDep = Annotated[BenefitStore, Depends(get_store)]

app = FastAPI(title="Benefits API")


def get_or_404(store: BenefitStore, benefit_id: int) -> BenefitPublic:
    if benefit_id not in store.rows:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Benefit not found")
    return store.rows[benefit_id]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/benefits")
def list_benefits(
    store: StoreDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[BenefitPublic]:
    return list(store.rows.values())[offset : offset + limit]


@app.post("/benefits", status_code=status.HTTP_201_CREATED)
def create_benefit(body: BenefitCreate, store: StoreDep) -> BenefitPublic:
    store.last_id += 1
    benefit = BenefitPublic(id=store.last_id, **body.model_dump())
    store.rows[benefit.id] = benefit
    return benefit


@app.get("/benefits/{benefit_id}")
def get_benefit(benefit_id: int, store: StoreDep) -> BenefitPublic:
    return get_or_404(store, benefit_id)


@app.patch("/benefits/{benefit_id}")
def update_benefit(
    benefit_id: int, body: BenefitUpdate, store: StoreDep
) -> BenefitPublic:
    benefit = get_or_404(store, benefit_id)
    # Only fields the client sent; null means "leave unchanged".
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    store.rows[benefit_id] = benefit.model_copy(update=changes)
    return store.rows[benefit_id]


@app.delete("/benefits/{benefit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_benefit(benefit_id: int, store: StoreDep) -> None:
    get_or_404(store, benefit_id)
    del store.rows[benefit_id]
