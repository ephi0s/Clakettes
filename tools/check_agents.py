#!/usr/bin/env python3
"""Valida las instrucciones para agentes: AGENTS.md, skills y skills-lock.json."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "AGENTS.md"
SKILLS = ROOT / ".agents" / "skills"
LOCK = ROOT / "skills-lock.json"
MAX_LINES = 150

VOLATILE = re.compile(
    r"\b\d+\s+(archivos?|tests?|routers?|servicios?|modelos?|migraciones?|widgets?|"
    r"l[ií]neas?|endpoints?|versiones?|locales?)\b",
    re.IGNORECASE,
)
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
COMMAND = re.compile(r"`/([a-z0-9-]+)`")


def main() -> int:
    errors: list[str] = []

    if not AGENTS.is_file():
        print("ERROR: falta AGENTS.md")
        return 1

    text = AGENTS.read_text(encoding="utf-8")
    lines = text.splitlines()

    if len(lines) > MAX_LINES:
        errors.append(f"AGENTS.md tiene {len(lines)} líneas; el presupuesto es {MAX_LINES}")

    for number, line in enumerate(lines, 1):
        for match in VOLATILE.finditer(line):
            errors.append(
                f"AGENTS.md:{number}: recuento volátil «{match.group(0)}»; "
                "usa rutas, símbolos o comandos"
            )

    for target in LINK.findall(text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        if not (ROOT / target.split("#", 1)[0]).resolve().exists():
            errors.append(f"AGENTS.md: enlace roto: {target}")

    for command in sorted(set(COMMAND.findall(text))):
        if not (ROOT / ".opencode" / "commands" / f"{command}.md").is_file():
            errors.append(f"AGENTS.md: comando referenciado inexistente: /{command}")

    skill_files = sorted(SKILLS.glob("*/SKILL.md"))
    for skill in skill_files:
        head = skill.read_text(encoding="utf-8").split("---", 2)
        if len(head) < 3 or "name:" not in head[1] or "description:" not in head[1]:
            errors.append(f"{skill.relative_to(ROOT)}: frontmatter sin name/description")

    try:
        lock = json.loads(LOCK.read_text(encoding="utf-8"))["skills"]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        errors.append(f"skills-lock.json ilegible: {exc}")
    else:
        for name, entry in sorted(lock.items()):
            file = SKILLS / name / "SKILL.md"
            if not file.is_file():
                errors.append(f"skills-lock.json: el skill {name} no existe")
                continue
            # Normaliza finales de línea: git puede entregar CRLF en Windows.
            content = file.read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(content).hexdigest() != entry.get("computedHash"):
                errors.append(f"skills-lock.json: hash desactualizado para {name}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"\n{len(errors)} problema(s) en las instrucciones para agentes")
        return 1

    print(
        f"OK: AGENTS.md ({len(lines)} líneas), "
        f"{len(skill_files)} skills y skills-lock.json coherentes"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
