import bcrypt
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from .base_service import BaseService

PRIVACY_POLICY_VERSION = "1.0"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


class UserService(BaseService[User, UserCreate, UserUpdate]):
    def __init__(self):
        super().__init__(User)

    def get_by_username(self, db: Session, username: str) -> User | None:
        return db.query(User).filter(User.username == username).first()

    def get_by_email(self, db: Session, email: str) -> User | None:
        return db.query(User).filter(User.email == email).first()

    def get_multi_paginated(
        self, db: Session, page: int = 1, size: int = 20, is_active: bool | None = None, role: str | None = None
    ):
        filters = []
        if is_active is not None:
            filters.append(User.is_active == is_active)
        if role:
            filters.append(User.role == role)
        return self.paginate_filtered(db, page, size, *filters)

    def get_public_users(self, db: Session, page: int = 1, size: int = 50) -> dict:
        """Devuelve una página de usuarios con solo sus campos públicos visibles."""
        query = db.query(User).filter(User.is_public).order_by(User.id.asc())
        result = self.paginate(query, page, size)
        result["items"] = [self.to_public_response(u) for u in result["items"]]
        return result

    def to_public_response(self, user: User) -> dict:
        """Construye un dict público desde un User, respetando la privacidad por campo."""
        data = {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name if user.is_public else None,
            "role": user.role,
            "avatar_url": user.avatar_url,
            "banner_url": getattr(user, "banner_url", None),
            "tagline": getattr(user, "tagline", None),
            "social_links": getattr(user, "social_links", None),
            "is_active": user.is_active,
            "created_at": user.created_at,
        }
        if user.is_public_email:
            data["email"] = user.email
        if user.is_public_bio:
            data["bio"] = user.bio
        if user.is_public_location:
            data["latitude"] = user.latitude
            data["longitude"] = user.longitude
        return data

    def to_authenticated_public_response(self, user: User) -> dict:
        """Dict público seguro para espectadores autenticados no admin; el email nunca se incluye."""
        data = {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name if user.is_public else None,
            "role": user.role,
            "avatar_url": user.avatar_url,
            "banner_url": getattr(user, "banner_url", None),
            "tagline": getattr(user, "tagline", None),
            "social_links": getattr(user, "social_links", None),
            "is_active": user.is_active,
            "created_at": user.created_at,
        }
        if user.is_public_bio:
            data["bio"] = user.bio
        if user.is_public_location:
            data["latitude"] = user.latitude
            data["longitude"] = user.longitude
        return data

    def create(self, db: Session, obj_in: UserCreate) -> User:
        obj_data = obj_in.model_dump()
        obj_data["password_hash"] = hash_password(obj_data.pop("password"))
        obj_data["privacy_policy_version"] = obj_data.get("privacy_policy_version") or PRIVACY_POLICY_VERSION
        obj_data["privacy_accepted_at"] = obj_data.get("privacy_accepted_at") or datetime.now(timezone.utc)
        db_obj = User(**obj_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def authenticate(self, db: Session, username: str, password: str) -> User | None:
        user = self.get_by_username(db, username)
        if not user or not verify_password(password, user.password_hash):
            return None
        return user

    def update(self, db: Session, id: int, obj_in: UserUpdate) -> User | None:
        db_obj = self.get(db, id)
        if not db_obj:
            return None
        update_data = obj_in.model_dump(exclude_unset=True)
        password = update_data.pop("password", None)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        if password:
            db_obj.password_hash = hash_password(password)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def erase_personal_data(self, db: Session, user: User) -> dict:
        from app.services.user_privacy_service import UserPrivacyService

        return UserPrivacyService().erase_personal_data(db, user)

    def export_personal_data(self, db: Session, user: User) -> dict:
        from app.services.user_privacy_service import UserPrivacyService

        return UserPrivacyService().export_personal_data(db, user)
