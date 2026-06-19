"""BlockBench-IA: agente que genera modelos 3D para Minecraft (Bedrock/Java) y Hytale.

El flujo es:
  descripción en lenguaje natural -> Claude diseña la geometría (salida estructurada)
  -> modelo canónico (huesos + cubos) -> exportadores por plataforma.
"""

from .model import normalize_model

__all__ = [
    "ModelAgent",
    "generate_model",
    "normalize_model",
    "BlockbenchDirector",
    "direct_blockbench",
    "connect_blockbench",
]
__version__ = "0.2.0"


def __getattr__(name):
    # Importa los módulos pesados de forma perezosa para que exportar (offline) no
    # exija tener instalados anthropic/mcp/pydantic.
    if name in ("ModelAgent", "generate_model"):
        from . import agent

        return getattr(agent, name)
    if name in ("BlockbenchDirector", "direct_blockbench"):
        from . import director

        return getattr(director, name)
    if name == "connect_blockbench":
        from .mcp_client import connect_blockbench

        return connect_blockbench
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
