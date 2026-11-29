from sqlmodel import Session, select

from app.models import Benefit

SEED: list[dict] = [
    {
        "title": "הנחה בארנונה לסטודנטים",
        "category": "דיור",
        "min_age": 18,
        "description": "הנחה של עד 30% בארנונה לסטודנטים הלומדים לתואר.",
    },
    {
        "title": "קצבת ילדים",
        "category": "משפחה",
        "min_age": 0,
        "description": "קצבה חודשית המשולמת להורים עבור כל ילד עד גיל 18.",
    },
    {
        "title": "מענק שחרור מצהל",
        "category": "כללי",
        "min_age": 18,
        "description": "מענק כספי הניתן לחיילים משוחררים לאחר סיום שירות חובה.",
    },
]


def seed_if_empty(session: Session) -> int:
    """Insert the demo rows only when the table is empty. Returns rows added."""
    if session.exec(select(Benefit).limit(1)).first() is not None:
        return 0
    # Seeds are input too: model_validate checks the limits; Benefit(**row) does not.
    session.add_all([Benefit.model_validate(row) for row in SEED])
    session.commit()
    return len(SEED)
