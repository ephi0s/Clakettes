from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.festival import Festival
from app.models.user import User
from app.models.shortfilm import ShortFilm


class SearchService:
    @staticmethod
    def _pattern(q: str) -> str:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    def search_all(self, db: Session, q: str, type: str = "all") -> dict:
        pattern = self._pattern(q)
        results: dict = {"festivals": [], "users": [], "shortfilms": []}

        if type in ("all", "festivals"):
            festivals = (
                db.query(Festival)
                .filter(
                    or_(
                        Festival.name.ilike(pattern, escape="\\"),
                        Festival.description.ilike(pattern, escape="\\"),
                        Festival.location.ilike(pattern, escape="\\"),
                    )
                )
                .limit(20)
                .all()
            )
            results["festivals"] = [
                {"id": f.id, "name": f.name, "location": f.location, "is_active": f.is_active} for f in festivals
            ]

        if type in ("all", "users"):
            users = (
                db.query(User)
                .filter(or_(User.username.ilike(pattern, escape="\\"), User.full_name.ilike(pattern, escape="\\")))
                .filter(User.is_public)
                .limit(20)
                .all()
            )
            results["users"] = [{"id": u.id, "username": u.username, "full_name": u.full_name} for u in users]

        if type in ("all", "shortfilms"):
            films = (
                db.query(ShortFilm)
                .filter(
                    or_(
                        ShortFilm.title.ilike(pattern, escape="\\"),
                        ShortFilm.description.ilike(pattern, escape="\\"),
                        ShortFilm.tags.ilike(pattern, escape="\\"),
                    )
                )
                .filter(ShortFilm.is_public)
                .limit(20)
                .all()
            )
            results["shortfilms"] = [
                {"id": f.id, "title": f.title, "duration": f.duration, "user_id": f.user_id} for f in films
            ]

        return results
