"""Read-only CalDAV (RFC 4791) surface over the shared agenda.

Only ``GET``/``HEAD``, ``PROPFIND``, ``REPORT`` and ``OPTIONS`` are served.
Every write verb is rejected by a catch-all registered last in this module, so
it can never shadow a real route, and a 307 redirect is never used: clients
send ``PROPFIND``/``REPORT`` with a body that a redirect would drop. Routes are
declared from the widest path to the narrowest so each one is matched before
the catch-alls that follow it.

Two collections are exposed per user — the ``agenda`` pseudo-collection (every
festival the user may see) plus one ``festival-<id>`` collection per festival.
``{principal}`` is either the raw DAV token or ``u<user_id>``, resolved by
:func:`app.dav.auth.resolve_principal_user` and echoed back verbatim.

``xmlbuild`` owns namespace prefixes, parsing and serialisation; this module
only maps them onto HTTP.

``GET``/``HEAD`` on the ICS representations honour ``If-None-Match`` with the
weak comparison of RFC 9110 13.1.2 and answer 304 with no body. The multistatus
verbs do not: they expose ETags as ``<D:getetag>`` properties, not as an HTTP
validator, so there is nothing to revalidate against.
"""

from datetime import datetime
from email.utils import formatdate
from functools import partial
from xml.etree.ElementTree import Element

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dav import auth as dav_auth
from app.dav import constants, xmlbuild
from app.dav.protocol import (
    CR_SENTINEL,
    PropertyMap,
    _apply_properties,
    _collection_href,
    _home_href,
    _href_property,
    _local_name,
    _multistatus,
    _not_found_response,
    _options_response,
    _principal_href,
    _prop_mode,
    _resource_href,
    _sync_token_response,
    dav_response,
    error_response,
)
from app.dav.xmlbuild import q
from app.models.event import Event
from app.models.festival import Festival
from app.models.user import User
from app.services.calendar_service import CalendarService
from app.services.dav_service import DavCalendar, DavService

NOT_MODIFIED = 304
UTC_BASIC_FORMAT = "%Y%m%dT%H%M%SZ"
HOME_DISPLAY_NAME = "Calendarios"

WEAK_ETAG_PREFIX = "W/"
ANY_ETAG = "*"

WRITE_METHODS = ["PUT", "POST", "DELETE", "PATCH", "MOVE", "COPY", "LOCK", "UNLOCK", "PROPPATCH"]

SUPPORTED_REPORTS = (
    "<D:supported-report>"
    "<D:report><C:calendar-query/></D:report>"
    "<D:report><C:calendar-multiget/></D:report>"
    "<D:report><D:sync-collection/></D:report>"
    "</D:supported-report>"
)
VALID_FILTER_TEST = "<C:valid-filter-test/>"
FINITE_DEPTH = "<D:propfind-finite-depth/>"

router = APIRouter()
xmlbuild.register_namespaces()

dav_service = DavService()
calendar_service = CalendarService()


def _dav_method(method: str):
    """Devuelve un decorador de ruta para un verbo WebDAV que FastAPI no define."""
    return partial(router.api_route, methods=[method], response_class=Response)


router.propfind = _dav_method("PROPFIND")
router.report = _dav_method("REPORT")


def _principal_properties(user: User, principal: str) -> PropertyMap:
    """Propiedades de la colección principal."""
    href = _href_property(_principal_href(principal))
    return {
        q("D", "resourcetype"): "",
        q("D", "displayname"): user.full_name or user.username or "",
        q("D", "current-user-principal"): href,
        q("D", "principal-URL"): href,
        q("D", "owner"): href,
        q("C", "calendar-home-set"): _href_property(_home_href(principal)),
    }


def _home_properties() -> PropertyMap:
    """Propiedades de la colección calendar-home."""
    return {
        q("D", "resourcetype"): [xmlbuild.el(q("D", "collection"))],
        q("D", "displayname"): HOME_DISPLAY_NAME,
    }


def _collection_properties(calendar: DavCalendar, etag: str | None, principal: str) -> PropertyMap:
    """Propiedades de una colección de calendario."""
    properties: PropertyMap = {
        q("D", "resourcetype"): [xmlbuild.el(q("D", "collection")), xmlbuild.el(q("C", "calendar"))],
        q("D", "displayname"): calendar.display_name or "",
        q("D", "getcontenttype"): constants.CT_CALENDAR,
        q("D", "owner"): _href_property(_principal_href(principal)),
        q("C", "supported-calendar-component-set"): [xmlbuild.el(q("C", "comp"), name="VEVENT")],
        q("C", "supported-calendar-data"): [
            xmlbuild.el(q("C", "calendar-data"), **{"content-type": "text/calendar", "version": "2.0"})
        ],
    }
    if calendar.description:
        properties[q("C", "calendar-description")] = calendar.description
    if etag:
        properties[q("D", "getetag")] = etag
        properties[q("D", "sync-token")] = dav_service.sync_token(etag)
    return properties


def _event_ics(event: Event, calendar: DavCalendar) -> str:
    """Cuerpo ICS de un evento dentro de una colección."""
    return dav_service.event_ics(event, event.festival, calendar)


def _resource_properties(event: Event, ics: str) -> PropertyMap:
    """Propiedades de un recurso VEVENT individual."""
    properties: PropertyMap = {
        q("D", "resourcetype"): "",
        q("D", "getetag"): dav_service.resource_etag(event),
        q("D", "getcontenttype"): constants.CT_VEVENT,
        q("D", "getcontentlength"): str(len(ics.encode("utf-8"))),
        q("C", "calendar-data"): ics.replace("\r", CR_SENTINEL),
    }
    if event.updated_at is not None:
        properties[q("D", "getlastmodified")] = formatdate(event.updated_at.timestamp(), usegmt=True)
    return properties


def _report_properties(event: Event, ics: str) -> PropertyMap:
    """Conjunto mínimo de propiedades que un REPORT devuelve por cada recurso coincidente."""
    return {
        q("D", "resourcetype"): "",
        q("D", "getetag"): dav_service.resource_etag(event),
        q("C", "calendar-data"): ics.replace("\r", CR_SENTINEL),
    }


async def _request_body(request: Request) -> Element | Response | None:
    """Parsea el cuerpo de la petición y devuelve 400 si está mal formado."""
    try:
        return xmlbuild.parse_body(await request.body())
    except ValueError:
        return error_response(400, description="Malformed XML body")


def _depth(request: Request) -> int | Response:
    """Lee la cabecera Depth y responde 400 si está mal formada."""
    try:
        return xmlbuild.request_depth(request)
    except ValueError:
        return error_response(400, FINITE_DEPTH)


def _authenticate(db: Session, request: Request, principal: str) -> User | Response:
    """Resuelve el segmento principal, recurriendo al desafío 401 compartido."""
    try:
        return dav_auth.resolve_principal_user(db, principal, request)
    except HTTPException:
        return dav_auth.unauthorized()


def _opaque_etag(tag: str) -> str | None:
    """Valor opaco de una entity-tag, sin el prefijo ``W/`` si lo hubiera.

    None significa que el texto no es una entity-tag bien formada.
    """
    if tag.startswith(WEAK_ETAG_PREFIX):
        tag = tag[len(WEAK_ETAG_PREFIX) :]
    if len(tag) < 2 or not tag.startswith('"') or not tag.endswith('"'):
        return None
    return tag[1:-1]


def _etag_matches(if_none_match: str | None, etag: str | None) -> bool:
    """True cuando ``If-None-Match`` selecciona la representación identificada por ``etag``.

    RFC 9110 13.1.2 da a GET la función de comparación débil, así que ``W/"x"`` y
    ``"x"`` coinciden y solo se ignora el prefijo débil; las etiquetas opacas se
    comparan byte a byte porque RFC 9110 8.8.3 hace esa comparación sensible a
    mayúsculas. ``*`` coincide porque quienes llaman solo preguntan cuando ya se
    resolvió y encontró una representación.

    Una cabecera presente pero que no es una lista de entity-tags bien formada no
    selecciona nada en lugar de fallar la petición: lo peor que puede hacer es
    responder con el cuerpo 200 completo, que es lo mismo que recibe un cliente
    sin esa cabecera.
    """
    if etag is None or not if_none_match:
        return False
    header = if_none_match.strip()
    if header == ANY_ETAG:
        return True
    current = _opaque_etag(etag)
    if current is None:
        return False
    return any(_opaque_etag(candidate) == current for candidate in (part.strip() for part in header.split(",")))


def _not_modified(headers: dict[str, str]) -> Response:
    """304 con los validadores de la representación a la que sustituye."""
    return Response(status_code=NOT_MODIFIED, headers=headers)


def _resolve_collection(db: Session, user: User, name: str) -> DavCalendar | None:
    """Busca una colección por nombre.

    Solo se devuelven colecciones a las que el usuario puede llegar realmente, así
    que un festival oculto, un id desconocido o una agenda desactivada resuelven a
    None y quien llama recibe 404 en lugar de un calendario vacío.
    """
    return dav_service.calendar_by_name(db, user, name)


def _event_id_from_resource(resource: str) -> int | None:
    """Parsea ``<id>.ics`` a un id de evento, o None si no lo es."""
    suffix = constants.RESOURCE_SUFFIX
    if not resource.endswith(suffix):
        return None
    digits = resource[: -len(suffix)]
    if not digits.isdigit():
        return None
    return int(digits)


def _festivals_by_id(db: Session) -> dict[int, Festival]:
    """Mapa de id a Festival para cada festival que alimenta un calendario."""
    festivals = db.query(Festival).filter(Festival.is_active.is_(True), Festival.show_in_calendar.is_(True)).all()
    return {festival.id: festival for festival in festivals}


def _time_range(root: Element) -> tuple[datetime, datetime] | None:
    """Lee el primer ``<C:time-range>`` de VEVENT; lanza ValueError si es inválido."""
    for element in root.iter():
        if _local_name(element.tag) != "comp-filter":
            continue
        if (element.get("name") or "").upper() != "VEVENT":
            continue
        for child in element.iter():
            if _local_name(child.tag) != "time-range":
                continue
            start_value = child.get("start")
            end_value = child.get("end")
            if not start_value or not end_value:
                continue
            start = datetime.strptime(start_value, UTC_BASIC_FORMAT)
            end = datetime.strptime(end_value, UTC_BASIC_FORMAT)
            if start >= end:
                raise ValueError("el inicio del rango temporal debe ser anterior al fin")
            return start, end
    return None


def _report_type(root: Element) -> str:
    """Nombre local del elemento report: la raíz del cuerpo o, si no, su único hijo.

    Los espacios de nombres se ignoran a propósito: un report se casa solo por nombre local.
    """
    own = _local_name(root.tag)
    if own:
        return own
    for element in root:
        if isinstance(element.tag, str):
            return _local_name(element.tag)
    return own


async def _propfind_principal(request: Request, db: Session, principal: str) -> Response:
    """PROPFIND sobre ``/dav/{principal}/``."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    depth = _depth(request)
    if isinstance(depth, Response):
        return depth
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    mode, requested = _prop_mode(body)
    found, missing = _apply_properties(_principal_properties(user, principal), mode, requested)
    return _multistatus([dav_response(_principal_href(principal), found, missing)])


async def _propfind_home(request: Request, db: Session, principal: str) -> Response:
    """PROPFIND sobre ``/dav/{principal}/calendars/``."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    depth = _depth(request)
    if isinstance(depth, Response):
        return depth
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    mode, requested = _prop_mode(body)

    home_available = _home_properties()
    home_found, home_missing = _apply_properties(home_available, mode, requested)
    responses = [dav_response(_home_href(principal), home_found, home_missing)]

    if depth >= 1:
        for calendar in dav_service.list_calendars(db, user):
            etag = dav_service.collection_etag(db, user, calendar.festival_id)
            available = _collection_properties(calendar, etag, principal)
            found, missing = _apply_properties(available, mode, requested)
            responses.append(dav_response(_collection_href(principal, calendar.name), found, missing))
    return _multistatus(responses)


async def _propfind_collection(request: Request, db: Session, principal: str, name: str) -> Response:
    """PROPFIND sobre ``/dav/{principal}/calendars/{collection}/``."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    calendar = _resolve_collection(db, user, name)
    if calendar is None:
        return error_response(404, description="Collection not found")
    depth = _depth(request)
    if isinstance(depth, Response):
        return depth
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    mode, requested = _prop_mode(body)

    etag = dav_service.collection_etag(db, user, calendar.festival_id)
    available = _collection_properties(calendar, etag, principal)
    found, missing = _apply_properties(available, mode, requested)
    responses = [dav_response(_collection_href(principal, calendar.name), found, missing)]

    if depth >= 1:
        for event in dav_service.events(db, user, calendar.festival_id):
            ics = _event_ics(event, calendar)
            resource_available = _resource_properties(event, ics)
            resource_found, resource_missing = _apply_properties(resource_available, mode, requested)
            href = _resource_href(principal, calendar.name, event.id)
            responses.append(dav_response(href, resource_found, resource_missing))
    return _multistatus(responses)


async def _load_event(
    request: Request, db: Session, principal: str, name: str, resource: str
) -> tuple[User, DavCalendar, Event] | Response:
    """Resuelve principal, colección y evento para una ruta de recurso."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    calendar = _resolve_collection(db, user, name)
    if calendar is None:
        return error_response(404, description="Collection not found")
    event_id = _event_id_from_resource(resource)
    if event_id is None:
        return error_response(404, description="Resource not found")
    event = dav_service.event(db, user, event_id, calendar.festival_id)
    if event is None:
        return error_response(404, description="Resource not found")
    return user, calendar, event


async def _propfind_resource(request: Request, db: Session, principal: str, name: str, resource: str) -> Response:
    """PROPFIND sobre un recurso ``.ics`` individual."""
    loaded = await _load_event(request, db, principal, name, resource)
    if isinstance(loaded, Response):
        return loaded
    _, calendar, event = loaded
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    mode, requested = _prop_mode(body)
    ics = _event_ics(event, calendar)
    found, missing = _apply_properties(_resource_properties(event, ics), mode, requested)
    href = _resource_href(principal, calendar.name, event.id)
    return _multistatus([dav_response(href, found, missing)])


async def _report_collection(request: Request, db: Session, principal: str, name: str) -> Response:
    """REPORT sobre ``/dav/{principal}/calendars/{collection}/``."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    calendar = _resolve_collection(db, user, name)
    if calendar is None:
        return error_response(404, description="Collection not found")
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    if body is None:
        return error_response(400, description="REPORT requires a body")

    report = _report_type(body)
    if report == "calendar-query":
        return await _report_calendar_query(body, db, user, principal, calendar)
    if report == "calendar-multiget":
        return await _report_calendar_multiget(body, db, user, principal, calendar)
    if report == "sync-collection":
        return _report_sync_collection(body, db, user, principal, calendar)
    if report == "principal-search-property-set":
        href = _principal_href(principal)
        return _multistatus([dav_response(href, {q("D", "principal-search-property-set"): ""})])
    return error_response(403, SUPPORTED_REPORTS, description=f"Unsupported report {report}")


async def _report_calendar_query(
    body: Element, db: Session, user: User, principal: str, calendar: DavCalendar
) -> Response:
    """REPORT ``calendar-query``: eventos filtrados de una colección."""
    try:
        window = _time_range(body)
    except ValueError:
        return error_response(403, VALID_FILTER_TEST, description="Invalid time-range")

    festival_ids = [calendar.festival_id] if calendar.festival_id is not None else None
    query = calendar_service.visible_events_query(db, user, festival_ids)
    if window is not None:
        start, end = window
        query = query.filter(func.coalesce(Event.end_date, Event.start_date) >= start, Event.start_date <= end)
    events = query.order_by(Event.start_date, Event.sort_order, Event.id).limit(constants.DAV_MAX_EVENTS).all()

    mode, requested = _prop_mode(body)
    responses = []
    for event in events:
        ics = _event_ics(event, calendar)
        found, missing = _apply_properties(_report_properties(event, ics), mode, requested)
        href = _resource_href(principal, calendar.name, event.id)
        responses.append(dav_response(href, found, missing))
    return _multistatus(responses)


async def _report_calendar_multiget(
    body: Element, db: Session, user: User, principal: str, calendar: DavCalendar
) -> Response:
    """REPORT ``calendar-multiget``: los href exactos que pidió el cliente."""
    mode, requested = _prop_mode(body)
    responses = []
    for element in body.iter():
        if element.tag != q("D", "href"):
            continue
        href = (element.text or "").strip()
        segment = href.rstrip("/").rsplit("/", 1)[-1]
        event_id = _event_id_from_resource(segment)
        event = None
        if event_id is not None:
            event = dav_service.event(db, user, event_id, calendar.festival_id)
        if event is None:
            responses.append(_not_found_response(href))
            continue
        ics = _event_ics(event, calendar)
        found, missing = _apply_properties(_report_properties(event, ics), mode, requested)
        responses.append(dav_response(href, found, missing))
    return _multistatus(responses)


def _report_sync_collection(body: Element, db: Session, user: User, principal: str, calendar: DavCalendar) -> Response:
    """REPORT ``sync-collection``: listado completo, o 204 si no cambió nada."""
    level = xmlbuild.find_text(body, q("D", "sync-level"))
    if level is not None and level.strip().lower() not in ("1", "infinite"):
        return error_response(403, "<D:supported-report/>", description="Only sync-level 1 is supported")

    etag = dav_service.collection_etag(db, user, calendar.festival_id)
    token = xmlbuild.find_text(body, q("D", "sync-token"))
    incoming = dav_service.etag_from_sync_token(token)
    if incoming is not None and etag is not None and incoming == etag:
        return Response(status_code=204)

    mode, requested = _prop_mode(body)
    responses = []
    if etag:
        responses.append(_sync_token_response(_collection_href(principal, calendar.name), dav_service.sync_token(etag)))
    for event in dav_service.events(db, user, calendar.festival_id):
        ics = _event_ics(event, calendar)
        found, missing = _apply_properties(_report_properties(event, ics), mode, requested)
        href = _resource_href(principal, calendar.name, event.id)
        responses.append(dav_response(href, found, missing))
    return _multistatus(responses)


async def _report_principal_or_home(request: Request, db: Session, principal: str, href: str) -> Response:
    """REPORT sobre el principal o el calendar home."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    body = await _request_body(request)
    if isinstance(body, Response):
        return body
    if body is None:
        return error_response(400, description="REPORT requires a body")

    report = _report_type(body)
    if report == "calendar-home-set":
        link = _href_property(_home_href(principal))
        return _multistatus([dav_response(href, {q("C", "calendar-home-set"): link})])
    if report == "principal-search-property-set":
        return _multistatus([dav_response(href, {q("D", "principal-search-property-set"): ""})])
    return error_response(403, SUPPORTED_REPORTS, description=f"Unsupported report {report}")


async def _get_feed(request: Request, db: Session, principal: str, name: str) -> Response:
    """GET ``/dav/{principal}/calendars/{collection}.ics``: el feed completo."""
    user = _authenticate(db, request, principal)
    if isinstance(user, Response):
        return user
    calendar = _resolve_collection(db, user, name)
    if calendar is None:
        return error_response(404, description="Collection not found")
    events = dav_service.events(db, user, calendar.festival_id)
    ics = dav_service.feed_ics(events, _festivals_by_id(db), calendar)
    headers = {"Content-Disposition": f'inline; filename="{calendar.name}{constants.RESOURCE_SUFFIX}"'}
    etag = dav_service.collection_etag(db, user, calendar.festival_id)
    if etag:
        headers["ETag"] = etag
    if _etag_matches(request.headers.get("if-none-match"), etag):
        return _not_modified(headers)
    return Response(content=ics.encode("utf-8"), media_type=constants.CT_CALENDAR, headers=headers)


async def _get_resource(request: Request, db: Session, principal: str, name: str, resource: str) -> Response:
    """GET de un recurso ``.ics`` individual."""
    loaded = await _load_event(request, db, principal, name, resource)
    if isinstance(loaded, Response):
        return loaded
    _, calendar, event = loaded
    ics = _event_ics(event, calendar)
    headers = {"ETag": dav_service.resource_etag(event)}
    if _etag_matches(request.headers.get("if-none-match"), headers["ETag"]):
        return _not_modified(headers)
    return Response(content=ics.encode("utf-8"), media_type=constants.CT_VEVENT, headers=headers)


@router.options("/", include_in_schema=False)
def options_root() -> Response:
    """OPTIONS sobre la raíz DAV."""
    return _options_response()


@router.options("/{dav_path:path}", include_in_schema=False)
def options_any(dav_path: str) -> Response:
    """OPTIONS sobre cualquier ruta DAV.

    Se registra antes que las rutas del principal para que toda URL DAV anuncie
    las clases de cumplimiento, autenticada o no.
    """
    return _options_response()


@router.propfind("/")
def propfind_root(request: Request, db: Session = Depends(get_db)) -> Response:
    """PROPFIND de raíz DAV: devuelve el principal del usuario autenticado."""
    token = dav_auth.token_from_request(request)
    user = dav_auth.user_by_token(db, token) if token else None
    if user is None or not user.is_active:
        return error_response(401, description="Authentication required")
    link = _href_property(_principal_href(token))
    return _multistatus([dav_response("/dav/", {q("D", "current-user-principal"): link})])


@router.get("/{principal}/calendars/{collection}.ics", operation_id="get_feed")
async def get_feed(request: Request, principal: str, collection: str, db: Session = Depends(get_db)) -> Response:
    """Descarga una colección completa como un único ICS (destino webcal://).

    Se registra antes que las rutas de colección para que un nombre terminado en
    ``.ics`` no se confunda con una colección.
    """
    return await _get_feed(request, db, principal, collection)


@router.head("/{principal}/calendars/{collection}.ics", operation_id="get_feed_head")
async def get_feed_head(request: Request, principal: str, collection: str, db: Session = Depends(get_db)) -> Response:
    """Variante HEAD de get_feed (solo cabeceras, sin cuerpo)."""
    return await _get_feed(request, db, principal, collection)


@router.get("/{principal}/calendars/{collection}/{resource}", operation_id="get_resource")
async def get_resource(
    request: Request, principal: str, collection: str, resource: str, db: Session = Depends(get_db)
) -> Response:
    """Descarga un evento individual como archivo ICS."""
    return await _get_resource(request, db, principal, collection, resource)


@router.head("/{principal}/calendars/{collection}/{resource}", operation_id="get_resource_head")
async def get_resource_head(
    request: Request, principal: str, collection: str, resource: str, db: Session = Depends(get_db)
) -> Response:
    """Variante HEAD de get_resource (solo cabeceras, sin cuerpo)."""
    return await _get_resource(request, db, principal, collection, resource)


@router.api_route(
    "/{principal}/calendars/{collection}/{resource}/",
    methods=["GET", "HEAD"],
    include_in_schema=False,
)
async def get_resource_slash(
    request: Request, principal: str, collection: str, resource: str, db: Session = Depends(get_db)
) -> Response:
    """Igual que get_resource, para clientes que añaden una barra final."""
    return await _get_resource(request, db, principal, collection, resource)


@router.api_route(
    "/{principal}/calendars/{collection}/{resource}",
    methods=["PROPFIND"],
    operation_id="propfind_resource_propfind",
)
@router.api_route(
    "/{principal}/calendars/{collection}/{resource}",
    methods=["REPORT"],
    operation_id="propfind_resource_report",
)
async def propfind_resource(
    request: Request, principal: str, collection: str, resource: str, db: Session = Depends(get_db)
) -> Response:
    """Describe un recurso ``.ics`` individual."""
    return await _propfind_resource(request, db, principal, collection, resource)


@router.api_route(
    "/{principal}/calendars/{collection}/{resource}/",
    methods=["PROPFIND", "REPORT"],
    include_in_schema=False,
)
async def propfind_resource_slash(
    request: Request, principal: str, collection: str, resource: str, db: Session = Depends(get_db)
) -> Response:
    """Igual que propfind_resource, para clientes que añaden una barra final."""
    return await _propfind_resource(request, db, principal, collection, resource)


@router.propfind("/{principal}/calendars/{collection}/")
async def propfind_collection(
    request: Request, principal: str, collection: str, db: Session = Depends(get_db)
) -> Response:
    """Lista una colección y sus eventos con Depth 1."""
    return await _propfind_collection(request, db, principal, collection)


@router.propfind("/{principal}/calendars/{collection}", include_in_schema=False)
async def propfind_collection_no_slash(
    request: Request, principal: str, collection: str, db: Session = Depends(get_db)
) -> Response:
    """Igual que propfind_collection, sin la barra final."""
    return await _propfind_collection(request, db, principal, collection)


@router.report("/{principal}/calendars/{collection}/")
async def report_collection(
    request: Request, principal: str, collection: str, db: Session = Depends(get_db)
) -> Response:
    """Ejecuta un report calendar-query, calendar-multiget o sync-collection."""
    return await _report_collection(request, db, principal, collection)


@router.report("/{principal}/calendars/{collection}", include_in_schema=False)
async def report_collection_no_slash(
    request: Request, principal: str, collection: str, db: Session = Depends(get_db)
) -> Response:
    """Igual que report_collection, sin la barra final."""
    return await _report_collection(request, db, principal, collection)


@router.propfind("/{principal}/calendars/")
async def propfind_home(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Lista el calendar home y sus colecciones con Depth 1."""
    return await _propfind_home(request, db, principal)


@router.propfind("/{principal}/calendars", include_in_schema=False)
async def propfind_home_no_slash(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Igual que propfind_home, sin la barra final."""
    return await _propfind_home(request, db, principal)


@router.propfind("/{principal}/")
async def propfind_principal(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Describe la colección principal."""
    return await _propfind_principal(request, db, principal)


@router.propfind("/{principal}", include_in_schema=False)
async def propfind_principal_no_slash(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Igual que propfind_principal, sin la barra final."""
    return await _propfind_principal(request, db, principal)


@router.report("/{principal}/calendars/")
async def report_home(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Ejecuta un report dirigido al propio calendar home."""
    return await _report_principal_or_home(request, db, principal, _home_href(principal))


@router.report("/{principal}/calendars", include_in_schema=False)
async def report_home_no_slash(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Igual que report_home, sin la barra final."""
    return await _report_principal_or_home(request, db, principal, _home_href(principal))


@router.report("/{principal}/")
async def report_principal(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Ejecuta un report dirigido a la colección principal."""
    return await _report_principal_or_home(request, db, principal, _principal_href(principal))


@router.report("/{principal}", include_in_schema=False)
async def report_principal_no_slash(request: Request, principal: str, db: Session = Depends(get_db)) -> Response:
    """Igual que report_principal, sin la barra final."""
    return await _report_principal_or_home(request, db, principal, _principal_href(principal))


@router.api_route("/{write_path:path}", methods=WRITE_METHODS, include_in_schema=False)
def write_not_allowed(write_path: str) -> Response:
    """Rechaza todo verbo de escritura: el servidor es de solo lectura.

    Se registra al final de este módulo para que solo capture lo que nada más
    haya coincidido.
    """
    return error_response(405, description="Read-only CalDAV server", headers={"Allow": constants.DAV_ALLOW})
