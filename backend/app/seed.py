from sqlmodel import Session, select

from app.models import Series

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


def seed_if_empty(session: Session) -> int:
    """Insert the demo rows only when the table is empty. Returns rows added."""
    if session.exec(select(Series).limit(1)).first() is not None:
        return 0
    session.add_all([Series.model_validate(row) for row in SEED])
    session.commit()
    return len(SEED)
