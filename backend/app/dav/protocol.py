"""Pure DAV/XML protocol helpers shared by the CalDAV router.

Nothing here touches the ORM, the database or FastAPI routing: the functions
only build and parse the XML payloads of the WebDAV/CalDAV responses, so
``app.routers.dav`` keeps the HTTP wiring and this module owns the protocol.
"""

from collections.abc import Iterable, Mapping
from urllib.parse import quote
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element

from fastapi import Response

from app.dav import constants, xmlbuild
from app.dav.xmlbuild import q

STATUS_MULTISTATUS = 207

CR_SENTINEL = "\ue000"

PropertyValue = str | list[Element]
PropertyMap = dict[str, PropertyValue]


def _fragment_elements(fragment: str) -> list[Element]:
    """Parse a raw XML fragment with every ``constants.NSMAP`` prefix bound."""
    decls = "".join(f' xmlns:{prefix}="{uri}"' for prefix, uri in constants.NSMAP.items())
    return list(ET.fromstring(f"<fragment{decls}>{fragment}</fragment>"))


def _href_property(href: str) -> list[Element]:
    """Property value for a link property such as ``<D:owner>``."""
    return [xmlbuild.el(q("D", "href"), text=href)]


def _propstat(properties: Mapping[str, PropertyValue], status: str) -> Element:
    """Build a ``<D:propstat>`` from expanded property names to their values.

    A ``str`` value becomes the text of the property element; a list of
    elements becomes its content. Escaping is left to the serialiser.
    """
    propstat = xmlbuild.el(q("D", "propstat"))
    prop = xmlbuild.child(propstat, q("D", "prop"))
    for name, value in properties.items():
        if isinstance(value, str):
            xmlbuild.child(prop, name, text=value)
        else:
            xmlbuild.child(prop, name).extend(value)
    xmlbuild.child(propstat, q("D", "status"), text=status)
    return propstat


def dav_response(href: str, found: Mapping[str, PropertyValue], missing: Iterable[str] = ()) -> Element:
    """Build a ``<D:response>`` for one href, split into 200 and 404 propstats."""
    element = xmlbuild.el(q("D", "response"))
    xmlbuild.child(element, q("D", "href"), text=href)
    if found:
        element.append(_propstat(found, "HTTP/1.1 200 OK"))
    missing_names = list(missing)
    if missing_names:
        element.append(_propstat(dict.fromkeys(missing_names, ""), "HTTP/1.1 404 Not Found"))
    return element


def error_response(
    status_code: int,
    condition_xml: str = "",
    description: str | None = None,
    headers: dict[str, str] | None = None,
) -> Response:
    """Build an XML ``<D:error>`` body with the given status code.

    ``condition_xml`` is the raw XML placed inside ``<D:error>``, either a
    precondition (``<D:propfind-finite-depth/>``) or a postcondition
    (``<D:supported-report>``).
    """
    root = xmlbuild.el(q("D", "error"))
    for element in _fragment_elements(condition_xml):
        root.append(element)
    if description:
        xmlbuild.child(root, q("D", "responsedescription"), text=description)
    all_headers = dict(headers or {})
    if status_code == 401:
        all_headers.setdefault("WWW-Authenticate", f'Basic realm="{constants.REALM}"')
    return Response(
        content=xmlbuild.document(root),
        status_code=status_code,
        media_type=constants.CT_XML,
        headers=all_headers,
    )


def _multistatus(responses: list[Element]) -> Response:
    """Serialise ``<D:multistatus>`` responses, restoring CRLF inside text.

    ``xmlbuild`` serialises with ElementTree, which would emit a bare CR that
    every XML parser collapses to LF, so calendar data carries a sentinel that
    is turned back into the ``&#13;`` entity here.
    """
    data = xmlbuild.multistatus(responses).replace(CR_SENTINEL.encode("utf-8"), b"&#13;")
    return Response(content=data, status_code=STATUS_MULTISTATUS, media_type=constants.CT_XML)


def _not_found_response(href: str) -> Element:
    """Build a bare 404 ``<D:response>`` for an href that does not resolve."""
    element = xmlbuild.el(q("D", "response"))
    xmlbuild.child(element, q("D", "href"), text=href)
    xmlbuild.child(element, q("D", "status"), text="HTTP/1.1 404 Not Found")
    return element


def _sync_token_response(href: str, token: str) -> Element:
    """Build the collection ``<D:response>`` carrying a sync token."""
    element = xmlbuild.el(q("D", "response"))
    xmlbuild.child(element, q("D", "href"), text=href)
    xmlbuild.child(element, q("D", "sync-token"), text=token)
    return element


def _options_response() -> Response:
    """Advertise the DAV compliance classes and the read-only method set."""
    return Response(
        status_code=200,
        headers={
            "DAV": constants.DAV_COMPLIANCE,
            "Allow": constants.DAV_ALLOW,
            "MS-Author-Via": "DAV",
            "Content-Length": "0",
        },
    )


def _segment(value: str) -> str:
    """Percent-encode a single path segment."""
    return quote(value, safe="")


def _principal_href(principal: str) -> str:
    return f"/dav/{_segment(principal)}/"


def _home_href(principal: str) -> str:
    return f"/dav/{_segment(principal)}/calendars/"


def _collection_href(principal: str, name: str) -> str:
    return f"/dav/{_segment(principal)}/calendars/{_segment(name)}/"


def _resource_href(principal: str, name: str, event_id: int) -> str:
    return f"/dav/{_segment(principal)}/calendars/{_segment(name)}/{event_id}{constants.RESOURCE_SUFFIX}"


def _local_name(tag: object) -> str:
    """Local part of an expanded ``{uri}local`` name (prefix-agnostic)."""
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _find_dav(root: Element | None, local: str) -> Element | None:
    """First descendant with the expanded name ``{DAV:}local``."""
    if root is None:
        return None
    target = q("D", local)
    for element in root.iter():
        if element.tag == target:
            return element
    return None


def _prop_mode(root: Element | None) -> tuple[str, list[str]]:
    """Return the requested mode (``prop``/``allprop``/``propname``) and names."""
    prop = _find_dav(root, "prop")
    if prop is not None:
        return "prop", [element.tag for element in prop if isinstance(element.tag, str)]
    if _find_dav(root, "allprop") is not None:
        return "allprop", []
    if _find_dav(root, "propname") is not None:
        return "propname", []
    return "allprop", []


def _apply_properties(available: PropertyMap, mode: str, requested: list[str]) -> tuple[PropertyMap, list[str]]:
    """Split ``available`` into the properties to send and the ones to 404."""
    if mode == "propname":
        return dict.fromkeys(available, ""), []
    if mode == "allprop":
        return dict(available), []
    found = {name: available[name] for name in requested if name in available}
    missing = [name for name in requested if name not in available]
    resourcetype = q("D", "resourcetype")
    if resourcetype in available:
        found.setdefault(resourcetype, available[resourcetype])
    return found, missing
