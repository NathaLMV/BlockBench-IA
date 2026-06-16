"""Mapeo UV de caja compartido (el mismo despliegue que usan Minecraft y Blockbench)."""

from __future__ import annotations

from typing import Dict, List


def box_uv_faces_px(size, uv) -> Dict[str, List[float]]:
    """Devuelve los rectángulos UV por cara en píxeles de textura.

    Layout estándar de "box UV" para una caja de tamaño [sx, sy, sz] con el
    desplazamiento [u, v]. Cada valor es [x1, y1, x2, y2] en píxeles.
    """
    sx, sy, sz = size
    u, v = uv
    return {
        # Caras laterales (banda central, alto = sy).
        "east": [u, v + sz, u + sz, v + sz + sy],
        "north": [u + sz, v + sz, u + sz + sx, v + sz + sy],
        "west": [u + sz + sx, v + sz, u + 2 * sz + sx, v + sz + sy],
        "south": [u + 2 * sz + sx, v + sz, u + 2 * sz + 2 * sx, v + sz + sy],
        # Tapas (banda superior, alto = sz).
        "up": [u + sz, v, u + sz + sx, v + sz],
        "down": [u + sz + sx, v, u + 2 * sz + sx, v + sz],
    }
