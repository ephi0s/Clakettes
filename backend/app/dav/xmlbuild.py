"""Utilidades para construir y parsear XML multistatus de WebDAV."""

from collections.abc import Iterable, Mapping
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element

from fastapi import Request

from app.dav import constants


def q(prefix: str, local: str) -> str:
    """Expande un prefijo de espacio de nombres a ``{uri}local``."""
    if prefix == "D":
        return f"{{{constants.DAV_NS}}}{local}"
    if prefix == "C":
        return f"{{{constants.CALDAV_NS}}}{local}"
    if prefix == "CS":
        return f"{{{constants.CALSERVER_NS}}}{local}"
    if prefix == "I":
        return f"{{{constants.ICAL_NS}}}{local}"
    return local


def register_namespaces() -> None:
    """Registra en ElementTree todos los espacios de nombres de ``constants.NSMAP``."""
    for prefix, uri in constants.NSMAP.items():
        ET.register_namespace(prefix, uri)


def el(qname: str, text: str | None = None, **attrs: str) -> Element:
    element = ET.Element(qname)
    if text is not None:
        element.text = text
    for key, value in attrs.items():
        element.set(key, value)
    return element


def child(parent: Element, qname: str, text: str | None = None, **attrs: str) -> Element:
    element = el(qname, text, **attrs)
    parent.append(element)
    return element


def sub_xml(parent: Element, qname: str, inner_xml: str) -> None:
    """Inserta un fragmento XML crudo como hijo de ``qname``."""
    root = ET.Element("root")
    for prefix, uri in constants.NSMAP.items():
        root.set(f"xmlns:{prefix}", uri)
    try:
        fragment = ET.fromstring(f"<root>{inner_xml}</root>")
    except ET.ParseError as exc:
        raise ValueError(f"Fragmento XML no válido: {exc}") from exc
    target = el(qname)
    for item in list(fragment):
        target.append(item)
    parent.append(target)


def document(root: Element) -> bytes:
    """Serializa con declaración XML en UTF-8 (sin formato bonito)."""
    register_namespaces()
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return data


def multistatus(responses: Iterable[Element]) -> bytes:
    """Construye la raíz ``<D:multistatus>`` con cada respuesta y la devuelve en bytes."""
    ms = el(q("D", "multistatus"))
    for response_el in responses:
        ms.append(response_el)
    return document(ms)


def response(href: str, found: Mapping[str, str], missing: Iterable[str] = ()) -> Element:
    """Construye un ``<D:response>`` para un href."""
    resp = el(q("D", "response"))
    child(resp, q("D", "href"), text=href)
    if found:
        propstat_ok = el(q("D", "propstat"))
        prop_ok = child(propstat_ok, q("D", "prop"))
        for prop_name, inner_xml in found.items():
            sub_xml(prop_ok, prop_name, inner_xml)
        child(propstat_ok, q("D", "status"), text="HTTP/1.1 200 OK")
        resp.append(propstat_ok)
    missing_list = list(missing)
    if missing_list:
        propstat_nf = el(q("D", "propstat"))
        prop_nf = child(propstat_nf, q("D", "prop"))
        for prop_name in missing_list:
            el_el = el(prop_name)
            prop_nf.append(el_el)
        child(propstat_nf, q("D", "status"), text="HTTP/1.1 404 Not Found")
        resp.append(propstat_nf)
    return resp


def parse_body(body: bytes | None) -> Element | None:
    """Parsea el cuerpo de la petición y devuelve el elemento raíz."""
    if not body:
        return None
    data = body.lstrip()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError("XML mal formado") from exc
    return root


def find_text(root: Element, qname: str) -> str | None:
    """Texto del primer descendiente (directo o anidado) con ese nombre expandido."""
    for elem in root.iter():
        if elem.tag == qname:
            text = elem.text
            if text is None:
                return None
            stripped = text.strip()
            return stripped if stripped else None
    return None


def findall_text(root: Element, qname: str) -> list[str]:
    results: list[str] = []
    for elem in root.iter():
        if elem.tag == qname:
            text = elem.text
            if text is not None:
                stripped = text.strip()
                if stripped:
                    results.append(stripped)
    return results


def request_depth(request: Request) -> int:
    """Lee y valida la cabecera ``Depth``."""
    depth = request.headers.get("depth")
    if depth is None:
        return 1
    depth_stripped = depth.strip().lower()
    if depth_stripped == "0":
        return 0
    if depth_stripped == "1":
        return 1
    if depth_stripped == "infinity":
        return 2**31 - 1
    raise ValueError("profundidad no válida")
