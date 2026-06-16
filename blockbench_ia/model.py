"""Normalización y validación del modelo canónico.

Los exportadores consumen un dict normalizado para no depender de Pydantic.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


def slug(name: str) -> str:
    """Convierte un nombre en un identificador seguro (minúsculas, guiones bajos)."""
    s = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower())
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "modelo"


def _vec3(value: Any, default: float = 0.0) -> List[float]:
    """Garantiza un vector de exactamente 3 componentes numéricos."""
    if not isinstance(value, (list, tuple)):
        value = []
    out = [float(v) for v in list(value)[:3]]
    while len(out) < 3:
        out.append(default)
    return out


def _vec2(value: Any) -> List[int]:
    """Garantiza un vector UV de 2 componentes enteros."""
    if not isinstance(value, (list, tuple)):
        value = []
    out = [int(round(float(v))) for v in list(value)[:2]]
    while len(out) < 2:
        out.append(0)
    return out


def normalize_model(data: Any) -> Dict[str, Any]:
    """Valida y normaliza la salida del agente a la forma canónica.

    Acepta un objeto Pydantic `GeneratedModel` o un dict equivalente.
    Lanza ValueError si el modelo no tiene huesos ni cubos utilizables.
    """
    if hasattr(data, "model_dump"):
        data = data.model_dump()
    if not isinstance(data, dict):
        raise ValueError("El modelo debe ser un dict o un GeneratedModel.")

    name = slug(str(data.get("name") or "modelo"))
    tw = int(data.get("texture_width") or 64) or 64
    th = int(data.get("texture_height") or 64) or 64

    raw_bones = data.get("bones") or []
    bone_names = {str(b.get("name")) for b in raw_bones if isinstance(b, dict) and b.get("name")}

    bones: List[Dict[str, Any]] = []
    total_cubes = 0
    used_names: set[str] = set()

    for i, b in enumerate(raw_bones):
        if not isinstance(b, dict):
            continue
        bname = slug(str(b.get("name") or f"hueso_{i}"))
        # Evita nombres de hueso duplicados.
        base = bname
        n = 2
        while bname in used_names:
            bname = f"{base}_{n}"
            n += 1
        used_names.add(bname)

        parent = b.get("parent")
        parent = str(parent) if parent else None
        # Descarta referencias a padres inexistentes.
        if parent is not None and parent not in bone_names:
            parent = None
        parent = slug(parent) if parent else None

        cubes: List[Dict[str, Any]] = []
        for j, c in enumerate(b.get("cubes") or []):
            if not isinstance(c, dict):
                continue
            cubes.append(
                {
                    "name": slug(str(c.get("name") or f"{bname}_cubo_{j}")),
                    "origin": _vec3(c.get("origin")),
                    "size": _vec3(c.get("size")),
                    "uv": _vec2(c.get("uv")),
                    "inflate": float(c.get("inflate") or 0.0),
                    "mirror": bool(c.get("mirror") or False),
                }
            )
        total_cubes += len(cubes)

        bones.append(
            {
                "name": bname,
                "parent": parent,
                "pivot": _vec3(b.get("pivot")),
                "cubes": cubes,
            }
        )

    if not bones or total_cubes == 0:
        raise ValueError("El modelo generado no contiene geometría (ni huesos ni cubos).")

    return {
        "name": name,
        "description": str(data.get("description") or ""),
        "texture_width": tw,
        "texture_height": th,
        "bones": bones,
    }


def iter_cubes(model: Dict[str, Any]):
    """Itera (hueso, cubo) sobre todo el modelo."""
    for bone in model["bones"]:
        for cube in bone["cubes"]:
            yield bone, cube
