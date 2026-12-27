"""Servicios de exportación: respuestas (CSV), inscripciones (CSV/PDF), asistentes (CSV), eventos (ICS/PDF).

CSV/ICS son stdlib puro. PDF usa reportlab con import perezoso dentro de
_build_pdf para no pagar el coste en arranques/peticiones que solo exportan CSV/ICS.
"""

import csv
from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO
from xml.sax.saxutils import escape

from sqlalchemy.orm import Session, selectinload

from app.models.form_definition import (
    FormDefinition,
    FormPage,
    FormField,
    FormResponse,
    FormFieldResponse,
)
from app.enums import FormFieldType


def _to_csv(headers: list[str], rows: list[list]) -> StringIO:
    """Construye un buffer CSV con BOM UTF-8 a partir de cabeceras y filas."""
    csv_buffer = StringIO()
    csv_buffer.write("\ufeff")
    writer = csv.writer(csv_buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    csv_buffer.seek(0)
    return csv_buffer


def _utc_format(dt: datetime) -> str:
    """Formatea un datetime como marca de tiempo UTC ICS (YYYYMMDDTHHMMSSZ)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _ics_text(value) -> str:
    """Escapa un valor de texto ICS (barra invertida, punto y coma, coma, salto de línea)."""
    return (
        str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")
    )


ICS_MAX_LINE_OCTETS = 75


def ics_fold(line: str) -> list[str]:
    """Divide una línea de contenido en líneas plegadas de 75 octetos como máximo.

    El plegado cuenta octetos, no caracteres, y nunca corta dentro de una secuencia
    multibyte UTF-8: un corte que caiga en un byte de continuación retrocede hasta el
    límite de carácter anterior. Cada continuación lleva un espacio inicial, así que
    ese espacio se descuenta de los 75 octetos disponibles para contenido.
    """
    data = line.encode("utf-8")
    if len(data) <= ICS_MAX_LINE_OCTETS:
        return [line]
    chunks: list[str] = []
    budget = ICS_MAX_LINE_OCTETS
    while data:
        cut = budget
        while 1 < cut < len(data) and (data[cut] & 0xC0) == 0x80:
            cut -= 1
        chunks.append(data[:cut].decode("utf-8"))
        data = data[cut:]
        budget = ICS_MAX_LINE_OCTETS - 1
    return chunks


def ics_calendar_body(lines: list[str]) -> str:
    """Une líneas de contenido en un flujo iCalendar: plegadas y terminadas en CRLF."""
    physical: list[str] = []
    for line in lines:
        chunks = ics_fold(line)
        physical.append(chunks[0])
        physical.extend(" " + chunk for chunk in chunks[1:])
    return "\r\n".join(physical) + "\r\n"


def _pdf_text(value) -> str:
    """Convierte un valor a texto Latin-1 para que las fuentes estándar de reportlab no fallen."""
    if value is None:
        return ""
    return str(value).encode("latin-1", errors="replace").decode("latin-1")


def export_form_responses_csv(db: Session, form_id: int) -> StringIO:
    form = (
        db.query(FormDefinition)
        .options(selectinload(FormDefinition.pages).selectinload(FormPage.fields).selectinload(FormField.options))
        .filter(FormDefinition.id == form_id)
        .first()
    )
    if not form:
        raise ValueError("Formulario no encontrado")

    fields: list[FormField] = []
    for page in form.pages:
        fields.extend(sorted(page.fields, key=lambda f: f.sort_order))

    field_map: dict[int, FormField] = {}
    option_map: dict[int, dict[str, str]] = {}
    for field in fields:
        field_map[field.id] = field
        option_map[field.id] = {opt.value: opt.label for opt in field.options}

    responses = (
        db.query(FormResponse)
        .options(selectinload(FormResponse.field_responses))
        .filter(FormResponse.form_id == form_id)
        .order_by(FormResponse.created_at)
        .all()
    )

    csv_buffer = StringIO()
    csv_buffer.write("\ufeff")
    writer = csv.writer(csv_buffer)

    headers = [f.label for f in fields]
    writer.writerow(headers)

    for response in responses:
        row = [""] * len(fields)
        fr_map: dict[int, FormFieldResponse] = {}
        for fr in response.field_responses:
            fr_map[fr.field_id] = fr
        for idx, field in enumerate(fields):
            fr = fr_map.get(field.id)
            if fr is None or fr.value is None:
                continue
            val = fr.value
            ftype = field.field_type.value if hasattr(field.field_type, "value") else field.field_type
            if ftype == FormFieldType.SELECT.value:
                row[idx] = option_map.get(field.id, {}).get(str(val), str(val))
            elif ftype == FormFieldType.MULTISELECT.value:
                if isinstance(val, list):
                    labels = []
                    for v in val:
                        label = option_map.get(field.id, {}).get(str(v), str(v))
                        labels.append(label)
                    row[idx] = "; ".join(labels)
                else:
                    row[idx] = str(val)
            else:
                row[idx] = str(val) if val is not None else ""
        writer.writerow(row)

    csv_buffer.seek(0)
    return csv_buffer


def load_festival_for_export(db, festival_id: int):
    """Festival con registros, usuarios y eventos precargados (evita N+1)."""
    from sqlalchemy.orm import selectinload

    from app.models.festival import Festival
    from app.models.registration import FestivalRegistration

    return (
        db.query(Festival)
        .options(
            selectinload(Festival.registrations).selectinload(FestivalRegistration.user),
            selectinload(Festival.events),
        )
        .filter(Festival.id == festival_id)
        .first()
    )


def load_event_for_attendee_export(db, event_id: int):
    """Evento con asistentes, usuarios y tipos de entrada precargados."""
    from sqlalchemy.orm import selectinload

    from app.models.event import Event, EventAttendee

    return (
        db.query(Event)
        .options(
            selectinload(Event.attendees).selectinload(EventAttendee.user),
            selectinload(Event.attendees).selectinload(EventAttendee.ticket_type),
        )
        .filter(Event.id == event_id)
        .first()
    )


def export_registrations_csv(festival) -> StringIO:
    """CSV de filas FestivalRegistration de un festival."""
    headers = ["id", "username", "full_name", "email", "status", "created_at", "notes"]
    rows = []
    for reg in festival.registrations:
        user = reg.user
        status = reg.status.value if hasattr(reg.status, "value") else reg.status
        rows.append(
            [
                reg.id,
                user.username if user else "",
                user.full_name if user else "",
                user.email if user else "",
                status,
                reg.created_at.isoformat() if reg.created_at else "",
                reg.notes or "",
            ]
        )
    return _to_csv(headers, rows)


def export_attendees_csv(event) -> StringIO:
    """CSV de filas EventAttendee de un evento."""
    headers = ["id", "user", "guest_name", "email", "ticket_type", "status", "checked_in_at"]
    rows = []
    for att in event.attendees:
        user = att.user
        email = user.email if user else (att.guest_email or "")
        rows.append(
            [
                att.id,
                user.username if user else "",
                att.guest_name or "",
                email,
                att.ticket_type.name if att.ticket_type else "",
                att.status,
                att.checked_in_at.isoformat() if att.checked_in_at else "",
            ]
        )
    return _to_csv(headers, rows)


def export_events_ics(festival) -> str:
    """Cadena de calendario ICS con un VEVENT por cada Event del festival."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Clakettes//Festival//ES",
        f"X-WR-CALNAME:{_ics_text(festival.name)}",
    ]
    now = _utc_format(datetime.now(timezone.utc))
    for event in festival.events:
        start = event.start_date
        end = event.end_date or (start + timedelta(hours=1))
        if end <= start:
            end = start + timedelta(hours=1)
        dtstart = _utc_format(start)
        dtend = _utc_format(end)
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:event-{event.id}@clakettes")
        lines.append(f"DTSTAMP:{now}")
        lines.append(f"DTSTART:{dtstart}")
        lines.append(f"DTEND:{dtend}")
        lines.append(f"SUMMARY:{_ics_text(event.title)}")
        location = event.venue or event.location
        if location:
            lines.append(f"LOCATION:{_ics_text(location)}")
        description = event.short_description or event.description
        if description:
            lines.append(f"DESCRIPTION:{_ics_text(description)}")
        lines.append(f"CATEGORIES:{_ics_text(event.event_type)}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return ics_calendar_body(lines)


def export_registrations_pdf(festival) -> bytes:
    """Informe PDF con una tabla de filas FestivalRegistration de un festival."""
    headers = ["id", "username", "full_name", "email", "status", "created_at", "notes"]
    rows = []
    for reg in festival.registrations:
        user = reg.user
        status = reg.status.value if hasattr(reg.status, "value") else reg.status
        rows.append(
            [
                reg.id,
                user.username if user else "",
                user.full_name if user else "",
                user.email if user else "",
                status,
                reg.created_at.isoformat() if reg.created_at else "",
                reg.notes or "",
            ]
        )
    return _build_pdf(festival.name, "Registrations", headers, rows)


def export_events_pdf(festival) -> bytes:
    """Informe PDF con el listado de Events de un festival."""
    headers = ["title", "start_date", "end_date", "location", "event_type"]
    rows = []
    for event in festival.events:
        rows.append(
            [
                event.title,
                event.start_date.isoformat() if event.start_date else "",
                event.end_date.isoformat() if event.end_date else "",
                event.venue or event.location or "",
                event.event_type,
            ]
        )
    return _build_pdf(festival.name, "Events", headers, rows)


def _build_pdf(title: str, subtitle: str, headers: list[str], rows: list[list]) -> bytes:
    """Renderiza un informe tabular con título a bytes PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18)
    heading_style = ParagraphStyle("heading", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14)
    cell_style = ParagraphStyle("cell", parent=styles["BodyText"], fontName="Helvetica", fontSize=8)

    story = [Paragraph(escape(_pdf_text(title)), title_style), Spacer(1, 12)]
    if subtitle:
        story.append(Paragraph(escape(_pdf_text(subtitle)), heading_style))
        story.append(Spacer(1, 12))

    table_data = [[Paragraph(_pdf_text(h), cell_style) for h in headers]]
    for row in rows:
        table_data.append([Paragraph(_pdf_text(c), cell_style) for c in row])
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#B8956E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
            ]
        )
    )
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
