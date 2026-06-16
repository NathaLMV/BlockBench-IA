"""Exportador a modelo de bloque/objeto de Minecraft Java.

Nota: los modelos Java son estáticos (no tienen huesos articulables) y Minecraft
limita las coordenadas al rango -16..32 por elemento. Por eso este exportador
aplana todos los cubos en una sola lista de `elements` y avisa si algún elemento
queda fuera de rango. Es ideal para modelos del tamaño de un bloque.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ..model import iter_cubes
from ._uv import box_uv_faces_px

_FACE_DIRS = ("north", "south", "east", "west", "up", "down")


def _scaled_uv(rect_px, tw: int, th: int) -> List[float]:
    x1, y1, x2, y2 = rect_px
    sx, sy = 16.0 / tw, 16.0 / th
    return [
        round(x1 * sx, 4),
        round(y1 * sy, 4),
        round(x2 * sx, 4),
        round(y2 * sy, 4),
    ]


def to_java(model: Dict[str, Any]) -> Dict[str, Any]:
    tw, th = model["texture_width"], model["texture_height"]
    elements: List[Dict[str, Any]] = []
    warnings: List[str] = []

    for _bone, c in iter_cubes(model):
        ox, oy, oz = c["origin"]
        sx, sy, sz = c["size"]
        infl = c.get("inflate", 0.0)
        frm = [ox - infl, oy - infl, oz - infl]
        to = [ox + sx + infl, oy + sy + infl, oz + sz + infl]

        for v in frm + to:
            if v < -16 or v > 32:
                warnings.append(c["name"])
                break

        faces_px = box_uv_faces_px(c["size"], c["uv"])
        faces = {
            d: {"uv": _scaled_uv(faces_px[d], tw, th), "texture": "#texture"}
            for d in _FACE_DIRS
        }

        elements.append({"name": c["name"], "from": frm, "to": to, "faces": faces})

    out: Dict[str, Any] = {
        "credit": "Generado con BlockBench-IA",
        "texture_size": [tw, th],
        "textures": {"texture": "", "particle": "#texture"},
        "elements": elements,
    }
    if warnings:
        out["__comment_blockbench_ia"] = (
            "Algunos cubos exceden el rango Java -16..32 y Minecraft podría "
            "rechazarlos: " + ", ".join(sorted(set(warnings)))
        )
    return out
