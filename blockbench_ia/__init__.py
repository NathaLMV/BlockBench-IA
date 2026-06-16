"""BlockBench-IA: agente que genera modelos 3D para Minecraft (Bedrock/Java) y Hytale.

El flujo es:
  descripción en lenguaje natural -> Claude diseña la geometría (salida estructurada)
  -> modelo canónico (huesos + cubos) -> exportadores por plataforma.
"""

from .model import normalize_model

__all__ = ["ModelAgent", "generate_model", "normalize_model"]
__version__ = "0.1.0"


def __getattr__(name):
    # Importa el agente de forma perezosa para que exportar (offline) no exija
    # tener instalados anthropic/pydantic.
    if name in ("ModelAgent", "generate_model"):
        from . import agent

        return getattr(agent, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
