"""Exportador a geometría de Minecraft Bedrock (.geo.json, format_version 1.16.0)."""

from __future__ import annotations

from typing import Any, Dict

from ..model import slug


def to_bedrock(model: Dict[str, Any]) -> Dict[str, Any]:
    bones = []
    for b in model["bones"]:
        bone: Dict[str, Any] = {"name": b["name"], "pivot": b["pivot"]}
        if b.get("parent"):
            bone["parent"] = b["parent"]

        cubes = []
        for c in b["cubes"]:
            cube: Dict[str, Any] = {
                "origin": c["origin"],
                "size": c["size"],
                "uv": c["uv"],
            }
            if c.get("inflate"):
                cube["inflate"] = c["inflate"]
            if c.get("mirror"):
                cube["mirror"] = True
            cubes.append(cube)
        if cubes:
            bone["cubes"] = cubes
        bones.append(bone)

    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry." + slug(model["name"]),
                    "texture_width": model["texture_width"],
                    "texture_height": model["texture_height"],
                    "visible_bounds_width": 4,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1, 0],
                },
                "bones": bones,
            }
        ],
    }
