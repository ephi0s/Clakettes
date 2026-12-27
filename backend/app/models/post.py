"""Modelo Post — publicaciones de muro (microblogging) en perfiles de usuario y festival."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Post(BaseModel):
    """Publicación de muro en un perfil de usuario o de festival.

    Las publicaciones de nivel superior apuntan a un solo muro (``target_user_id``
    xor ``festival_id``). Las respuestas referencian ``parent_post_id`` y heredan
    el ámbito del padre. ``embed_url``/``embed_type`` guardan incrustaciones
    multimedia reconocidas (youtube, vimeo, dailymotion, odysee, ivoox, podimo,
    generic). Los adjuntos de imagen/animación quedan reservados y desactivados.
    """

    __tablename__ = "posts"

    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    festival_id = Column(Integer, ForeignKey("festivals.id"), nullable=True, index=True)
    parent_post_id = Column(Integer, ForeignKey("posts.id"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    embed_url = Column(String(1000), nullable=True)
    embed_type = Column(String(30), nullable=True)
    allow_replies = Column(Boolean, default=True)
    is_pinned = Column(Boolean, default=False)
    is_hidden = Column(Boolean, default=False)

    author = relationship("User", foreign_keys=[author_id])
    target_user = relationship("User", foreign_keys=[target_user_id])
    festival = relationship("Festival")
    replies = relationship("Post", back_populates="parent", cascade="all, delete-orphan")
    parent = relationship("Post", back_populates="replies", remote_side="Post.id")
