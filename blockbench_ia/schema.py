"""Esquema de salida estructurada que Claude rellena al diseñar un modelo.

Se mantiene plano a propósito (los huesos se enlazan por nombre de `parent` en
lugar de anidarse) porque las salidas estructuradas de la API no admiten
esquemas recursivos.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class Cube(BaseModel):
    """Una caja única dentro de un hueso.

    Coordenadas estilo Bedrock: 16 unidades = 1 bloque, eje Y hacia arriba,
    `origin` es la esquina mínima (la de menor X/Y/Z) de la caja.
    """

    name: str = Field(description="Nombre corto y descriptivo del cubo, p. ej. 'cabeza'.")
    origin: List[float] = Field(description="Esquina mínima [x, y, z] en píxeles.")
    size: List[float] = Field(description="Tamaño [ancho_x, alto_y, fondo_z] en píxeles.")
    uv: List[int] = Field(description="Desplazamiento UV de caja [u, v] en píxeles de textura.")
    inflate: float = Field(default=0.0, description="Inflado uniforme en píxeles (puede ser negativo).")
    mirror: bool = Field(default=False, description="Si el mapeo UV está reflejado.")


class Bone(BaseModel):
    """Un hueso (grupo articulable) que contiene cubos."""

    name: str = Field(description="Nombre único del hueso, p. ej. 'pierna_derecha'.")
    parent: Optional[str] = Field(default=None, description="Nombre del hueso padre, o null si es raíz.")
    pivot: List[float] = Field(description="Punto de rotación [x, y, z] en píxeles.")
    cubes: List[Cube] = Field(default_factory=list, description="Cubos que pertenecen a este hueso.")


class GeneratedModel(BaseModel):
    """El modelo completo tal como lo produce el agente."""

    name: str = Field(description="Nombre del modelo en minúsculas y con guiones bajos, p. ej. 'robot_pequeno'.")
    description: str = Field(description="Resumen de una frase de lo que representa el modelo.")
    texture_width: int = Field(description="Ancho de la textura en píxeles (potencia de 2 recomendada).")
    texture_height: int = Field(description="Alto de la textura en píxeles (potencia de 2 recomendada).")
    bones: List[Bone] = Field(description="Lista plana de huesos enlazados por nombre de padre.")
