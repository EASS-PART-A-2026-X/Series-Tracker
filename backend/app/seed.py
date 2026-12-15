from sqlmodel import Session, select

from app.models import Series

SEED: list[dict] = [
    {
        "title": "Severance",
        "genre": "Sci-Fi",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Stopped after episode 4 in season 2.",
    },
    {
        "title": "The Apothecary Diaries",
        "genre": "Anime",
        "season": 1,
        "episode": 18,
        "status": "Watching",
        "notes": "Tracking Maomao and Jinshi episodes.",
    },
    {
        "title": "Chernobyl",
        "genre": "Drama",
        "season": 1,
        "episode": 5,
        "status": "Completed",
        "notes": "Completed miniseries.",
    },
]


def seed_if_empty(session: Session) -> int:
    """Insert the demo rows only when the table is empty. Returns rows added."""
    if session.exec(select(Series).limit(1)).first() is not None:
        return 0
    session.add_all([Series.model_validate(row) for row in SEED])
    session.commit()
    return len(SEED)
