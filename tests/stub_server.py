"""Servidor MCP de prueba (Streamable HTTP) que imita 2 herramientas de Blockbench.

Solo para verificación local de la capa de conexión; no forma parte del producto.
Uso: python tests/stub_server.py [puerto]
"""

import sys

from mcp.server.fastmcp import FastMCP

port = int(sys.argv[1]) if len(sys.argv) > 1 else 3999
mcp = FastMCP("blockbench-stub", host="127.0.0.1", port=port)


@mcp.tool()
def list_outliner() -> str:
    """Devuelve el contenido actual del outliner."""
    return "outliner vacío"


@mcp.tool()
def add_cube(name: str, origin: list[float], size: list[float]) -> str:
    """Crea un cubo en el proyecto."""
    return f"cubo '{name}' creado en {origin} tamaño {size}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
