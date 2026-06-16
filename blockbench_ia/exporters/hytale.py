"""Exportador para Hytale.

Hytale no tiene (aún) un esquema de modelo oficial y público, por lo que este
exportador produce una representación genérica de huesos/cubos que conserva toda
la geometría. Para editar en Blockbench se acompaña de un .hytale.bbmodel en
formato genérico ("free"); ver exporters/__init__.py.

Si en el futuro se publica un formato oficial de Hytale, basta con adaptar este
archivo: el modelo canónico de entrada ya contiene toda la información necesaria.
"""

from __future__ import annotations

from typing import Any, Dict

from ..model import slug


def to_hytale(model: Dict[str, Any]) -> Dict[str, Any]:
    bones = []
    for b in model["bones"]:
        bones.append(
            {
                "name": b["name"],
                "parent": b.get("parent"),
                "pivot": b["pivot"],
                "cubes": [
                    {
                        "name": c["name"],
                        "origin": c["origin"],
                        "size": c["size"],
                        "uv": c["uv"],
                        "inflate": c.get("inflate", 0.0),
                        "mirror": c.get("mirror", False),
                    }
                    for c in b["cubes"]
                ],
            }
        )

    return {
        "format": "blockbench_ia.hytale.v1",
        "note": (
            "Hytale no tiene un esquema de modelo oficial público. Esta es una "
            "representacion generica de huesos/cubos (coordenadas estilo Bedrock). "
            "Importa el archivo .hytale.bbmodel en Blockbench para editar."
        ),
        "identifier": "hytale." + slug(model["name"]),
        "name": model["name"],
        "description": model.get("description", ""),
        "texture_width": model["texture_width"],
        "texture_height": model["texture_height"],
        "bones": bones,
    }
