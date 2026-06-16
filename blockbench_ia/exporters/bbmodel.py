"""Exportador al formato nativo de Blockbench (.bbmodel).

Soporta dos formatos:
  - "bedrock": usa box UV (uv_offset) -> ideal para Minecraft Bedrock.
  - "free":    usa UV por cara         -> formato genérico (lo usamos para Hytale).
"""

from __future__ import annotations

import uuid as _uuid
from typing import Any, Dict, List

from ._uv import box_uv_faces_px

_FACE_DIRS = ("north", "east", "south", "west", "up", "down")


def _uid() -> str:
    return str(_uuid.uuid4())


def _element(cube: Dict[str, Any], fmt: str) -> Dict[str, Any]:
    ox, oy, oz = cube["origin"]
    sx, sy, sz = cube["size"]
    box_uv = fmt == "bedrock"

    faces_px = box_uv_faces_px(cube["size"], cube["uv"])
    faces = {
        d: {"uv": [round(v, 4) for v in faces_px[d]], "texture": None}
        for d in _FACE_DIRS
    }

    el: Dict[str, Any] = {
        "name": cube["name"],
        "box_uv": box_uv,
        "rescale": False,
        "locked": False,
        "render_order": "default",
        "allow_mirror_modeling": True,
        "from": [ox, oy, oz],
        "to": [ox + sx, oy + sy, oz + sz],
        "inflate": cube.get("inflate", 0.0),
        "mirror_uv": bool(cube.get("mirror", False)),
        "color": 0,
        "origin": [ox + sx / 2.0, oy + sy / 2.0, oz + sz / 2.0],
        "uv_offset": list(cube["uv"]),
        "faces": faces,
        "type": "cube",
        "uuid": _uid(),
    }
    return el


def _build_tree(model: Dict[str, Any], elem_uuid_by_cube: Dict[int, str]):
    """Construye el árbol del outliner a partir de la lista plana de huesos."""
    groups: Dict[str, Dict[str, Any]] = {}
    children_of: Dict[str | None, List[str]] = {}

    for b in model["bones"]:
        guid = _uid()
        cube_uuids = [elem_uuid_by_cube[id(c)] for c in b["cubes"]]
        groups[b["name"]] = {
            "name": b["name"],
            "origin": b["pivot"],
            "color": 0,
            "uuid": guid,
            "export": True,
            "mirror_uv": False,
            "isOpen": True,
            "locked": False,
            "visibility": True,
            "autouv": 0,
            "children": cube_uuids,  # los grupos hijos se añaden después
        }
        children_of.setdefault(b.get("parent"), []).append(b["name"])

    # Adjunta los grupos hijos a sus padres.
    for parent, names in children_of.items():
        if parent is None:
            continue
        if parent in groups:
            for child_name in names:
                groups[parent]["children"].append(groups[child_name])

    roots = [groups[name] for name in children_of.get(None, [])]
    return roots


def to_bbmodel(model: Dict[str, Any], fmt: str = "bedrock") -> Dict[str, Any]:
    if fmt not in ("bedrock", "free"):
        raise ValueError("fmt debe ser 'bedrock' o 'free'.")

    tw, th = model["texture_width"], model["texture_height"]

    elements: List[Dict[str, Any]] = []
    elem_uuid_by_cube: Dict[int, str] = {}
    for b in model["bones"]:
        for c in b["cubes"]:
            el = _element(c, fmt)
            elem_uuid_by_cube[id(c)] = el["uuid"]
            elements.append(el)

    outliner = _build_tree(model, elem_uuid_by_cube)

    return {
        "meta": {
            "format_version": "4.5",
            "model_format": "bedrock" if fmt == "bedrock" else "free",
            "box_uv": fmt == "bedrock",
            "creation_tool": "BlockBench-IA",
        },
        "name": model["name"],
        "model_identifier": model["name"],
        "visible_box": [1, 1, 0],
        "resolution": {"width": tw, "height": th},
        "elements": elements,
        "outliner": outliner,
        "textures": [],
    }
