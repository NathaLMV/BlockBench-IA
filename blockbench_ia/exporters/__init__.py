"""Exportadores por plataforma.

Cada exportador recibe un modelo canónico normalizado y devuelve una lista de
pares (sufijo_de_archivo, contenido_json).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

from .bedrock import to_bedrock
from .bbmodel import to_bbmodel
from .hytale import to_hytale
from .java import to_java

ExportResult = List[Tuple[str, Any]]

EXPORTERS: Dict[str, Callable[[Dict[str, Any]], ExportResult]] = {
    "bedrock": lambda m: [(".geo.json", to_bedrock(m))],
    "java": lambda m: [(".json", to_java(m))],
    "bbmodel": lambda m: [(".bbmodel", to_bbmodel(m, fmt="bedrock"))],
    "hytale": lambda m: [
        (".hytale.json", to_hytale(m)),
        (".hytale.bbmodel", to_bbmodel(m, fmt="free")),
    ],
}

PLATFORMS = tuple(EXPORTERS.keys())

__all__ = ["EXPORTERS", "PLATFORMS", "to_bedrock", "to_java", "to_bbmodel", "to_hytale"]
