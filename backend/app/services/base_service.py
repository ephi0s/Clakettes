"""Servicio base CRUD genérico con operaciones tipadas.

Todos los servicios de entidad heredan de esta base para obtener CRUD + paginación
consistentes. Usa estilo SQLAlchemy 2.0 con ``model_dump()`` de Pydantic v2.
"""

from sqlalchemy.orm import Query, Session
from sqlalchemy.exc import IntegrityError
from typing import Generic, TypeVar, Type, Optional
from pydantic import BaseModel
from pydantic.networks import AnyUrl

from app.errors import AppError

# Variables de tipo para el CRUD genérico
ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Servicio CRUD genérico parametrizado por el modelo y sus esquemas.

    Proporciona ``get``, ``create``, ``update`` (parcial), ``delete`` y ``paginate``
    para construir respuestas paginadas.

    Uso:
        class UserService(BaseService[User, UserCreate, UserUpdate]):
            pass

        user_service = UserService(User)
    """

    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, id: int) -> Optional[ModelType]:
        """Obtiene un único registro por clave primaria."""
        return db.query(self.model).filter(self.model.id == id).first()

    @staticmethod
    def _dump(obj_in: BaseModel, exclude_unset: bool = False) -> dict:
        data = obj_in.model_dump(exclude_unset=exclude_unset)
        for key, value in data.items():
            if isinstance(value, AnyUrl):
                data[key] = str(value)
        return data

    def create(self, db: Session, obj_in: CreateSchemaType) -> ModelType:
        """Crea un nuevo registro a partir de un esquema Pydantic.

        Usa ``model_dump()`` para convertir el esquema a dict y luego instancia el
        modelo. Hace commit y refresh para obtener campos generados por la BD (id, marcas de tiempo).
        """
        obj_data = self._dump(obj_in)
        db_obj = self.model(**obj_data)
        db.add(db_obj)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise AppError(409, "El recurso ya existe o viola restricciones", code="conflict") from e
        db.refresh(db_obj)
        return db_obj

    def update(self, db: Session, id: int, obj_in: UpdateSchemaType) -> Optional[ModelType]:
        """Actualización parcial: solo se modifican los campos proporcionados en el esquema.

        Usa ``exclude_unset=True`` para ignorar campos no enviados en la petición.
        Devuelve None si no se encuentra el registro.
        """
        db_obj = self.get(db, id)
        if not db_obj:
            return None
        update_data = self._dump(obj_in, exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            raise AppError(409, "La actualización viola restricciones", code="conflict") from e
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, id: int) -> Optional[ModelType]:
        """Elimina un registro por ID. Devuelve el objeto eliminado o None si no existe."""
        db_obj = self.get(db, id)
        if not db_obj:
            return None
        db.delete(db_obj)
        db.commit()
        return db_obj

    MAX_PAGE_SIZE = 100

    def paginate(self, query: Query, page: int, size: int) -> dict:
        """Aplica paginación a una consulta y devuelve el sobre estándar.

        Args:
            query: Consulta SQLAlchemy (ya filtrada/ordenada).
            page: Número de página (base 1, acotado a >= 1).
            size: Tamaño de página, acotado a [1, MAX_PAGE_SIZE] para limitar memoria/latencia.

        Returns:
            Dict con items, total, page, size, pages; coincide con el formato de respuesta de la API.
        """
        page = max(1, page)
        size = min(max(1, size), self.MAX_PAGE_SIZE)
        total = query.order_by(None).count()
        items = query.offset((page - 1) * size).limit(size).all()
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "pages": max(1, (total + size - 1) // size),
        }

    def paginate_filtered(self, db: Session, page: int, size: int, *filters, order_by=None) -> dict:
        """Pagina ``self.model`` con filtros en SQL (evita paginación en memoria).

        Sustituye a los clones ``get_all_paginated`` por servicio: los filtros se ejecutan
        en SQL, así que solo se trae la página solicitada. Úsalo para filtros de igualdad
        simples; para joins/eager loading construye una consulta propia + paginate().
        """
        query = db.query(self.model)
        for criterion in filters:
            query = query.filter(criterion)
        if order_by is None:
            pk = getattr(self.model, "id", None)
            if pk is not None:
                query = query.order_by(pk)
        else:
            query = query.order_by(order_by)
        return self.paginate(query, page, size)
