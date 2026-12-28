from sqlmodel import Session, select

from app.auth import hash_password
from app.models import Series, User

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo1234"

SEED: list[dict] = [
    {
        "title": "Brooklyn Nine-Nine",
        "genre": "Comedy",
        "season": 5,
        "episode": 14,
        "status": "Watching",
        "notes": "Halloween heist episodes never miss.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/402/1007484.jpg",
    },
    {
        "title": "Modern Family",
        "genre": "Comedy",
        "season": 11,
        "episode": 18,
        "status": "Completed",
        "notes": "Ultimate comfort rewatch from start to finish.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/359/898320.jpg",
    },
    {
        "title": "Emily in Paris",
        "genre": "Comedy",
        "season": 4,
        "episode": 7,
        "status": "Plan to Watch",
        "notes": "Saving the Rome getaway episodes for the weekend.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/652/1630937.jpg",
    },
    {
        "title": "Wednesday",
        "genre": "Fantasy & Teen",
        "season": 2,
        "episode": 4,
        "status": "Watching",
        "notes": "Nevermore mystery is even more fun this season.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/657/1643958.jpg",
    },
    {
        "title": "Stranger Things",
        "genre": "Fantasy & Teen",
        "season": 5,
        "episode": 1,
        "status": "Plan to Watch",
        "notes": "Saving the final season premiere for movie night.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/595/1489169.jpg",
    },
    {
        "title": "Bridgerton",
        "genre": "Fantasy & Teen",
        "season": 3,
        "episode": 8,
        "status": "Completed",
        "notes": "Polin storyline and soundtrack were peak romance.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/614/1535959.jpg",
    },
    {
        "title": "Spy x Family",
        "genre": "Anime",
        "season": 2,
        "episode": 9,
        "status": "Watching",
        "notes": "Anya's reactions make every single episode.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/590/1477119.jpg",
    },
    {
        "title": "Dandadan",
        "genre": "Anime",
        "season": 2,
        "episode": 6,
        "status": "Watching",
        "notes": "Wildest energy and animation comedy of the year.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/537/1344868.jpg",
    },
    {
        "title": "Demon Slayer",
        "genre": "Anime",
        "season": 4,
        "episode": 5,
        "status": "Watching",
        "notes": "Hashira Training arc looks unreal in motion.",
        "image_url": "https://static.tvmaze.com/uploads/images/original_untouched/456/1140750.jpg",
    },
]


def ensure_demo_user(session: Session) -> User:
    """Ensure the starter demo user exists and return it."""
    existing = session.exec(select(User).where(User.username == DEMO_USERNAME)).first()
    if existing is not None:
        return existing
    demo = User(username=DEMO_USERNAME, password_hash=hash_password(DEMO_PASSWORD))
    session.add(demo)
    session.commit()
    session.refresh(demo)
    return demo


def seed_if_empty(session: Session) -> int:
    """Ensure the demo user exists and seed starter series if the table is empty."""
    demo = ensure_demo_user(session)
    assert demo.id is not None

    # Backfill any legacy rows created prior to multi-user auth.
    orphan_rows = session.exec(select(Series).where(Series.user_id.is_(None))).all()  # type: ignore[union-attr]
    if orphan_rows:
        for row in orphan_rows:
            row.user_id = demo.id
        session.commit()

    if session.exec(select(Series).limit(1)).first() is not None:
        return 0
    session.add_all(
        [Series.model_validate({**row, "user_id": demo.id}) for row in SEED]
    )
    session.commit()
    return len(SEED)
