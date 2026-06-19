"""Conexión al servidor MCP del plugin de Blockbench (jasonjgardner/blockbench-mcp-plugin).

El plugin expone un servidor Streamable HTTP (por defecto en
http://localhost:3000/bb-mcp). Como es un servidor local, no es alcanzable por el
conector `mcp_servers` por URL de la API de Anthropic (que corre en la nube), así
que nos conectamos con un cliente MCP local y pasamos sus herramientas a Claude.
"""

from __future__ import annotations

import contextlib
import os
from typing import Any, Dict, List, Tuple

DEFAULT_MCP_URL = os.environ.get("BLOCKBENCH_MCP_URL", "http://localhost:3000/bb-mcp")


def _friendly_connection_error(url: str, exc: Exception) -> RuntimeError:
    return RuntimeError(
        f"No se pudo conectar al servidor MCP de Blockbench en {url}.\n"
        "Comprueba que:\n"
        "  1) Blockbench está abierto,\n"
        "  2) el plugin 'MCP' está instalado (File > Plugins > Load Plugin from URL:\n"
        "     https://jasonjgardner.github.io/blockbench-mcp-plugin/mcp.js),\n"
        "  3) el servidor MCP está activado y el puerto/endpoint coinciden\n"
        "     (Settings > General > MCP Server Port / MCP Server Endpoint).\n"
        f"Detalle: {exc}"
    )


def mcp_tools_to_anthropic(mcp_tools) -> List[Dict[str, Any]]:
    """Convierte las herramientas MCP a definiciones de tool para la API de Anthropic."""
    tools: List[Dict[str, Any]] = []
    for t in mcp_tools:
        schema = getattr(t, "inputSchema", None) or {"type": "object", "properties": {}}
        tools.append(
            {
                "name": t.name,
                "description": getattr(t, "description", "") or "",
                "input_schema": schema,
            }
        )
    return tools


def mcp_result_to_text(result: Any) -> Tuple[str, bool]:
    """Aplana el resultado de una llamada MCP a (texto, es_error)."""
    is_error = bool(getattr(result, "isError", False))
    parts: List[str] = []
    for block in getattr(result, "content", None) or []:
        text = getattr(block, "text", None)
        if text is not None:
            parts.append(text)
        else:
            btype = getattr(block, "type", "desconocido")
            parts.append(f"[contenido {btype} no textual]")
    structured = getattr(result, "structuredContent", None)
    if not parts and structured is not None:
        parts.append(str(structured))
    return ("\n".join(parts) if parts else "(sin salida)"), is_error


@contextlib.asynccontextmanager
async def connect_blockbench(url: str = DEFAULT_MCP_URL):
    """Context manager async que entrega (session, anthropic_tools).

    Mantén el bloque `async with` abierto mientras dirijas a Blockbench: la sesión
    MCP conserva el estado del proyecto entre llamadas.
    """
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Falta la dependencia 'mcp'. Instala con: pip install -r requirements.txt"
        ) from exc

    ready = False
    try:
        async with streamablehttp_client(url) as (read, write, *_rest):
            async with ClientSession(read, write) as session:
                await session.initialize()
                listed = await session.list_tools()
                tools = mcp_tools_to_anthropic(listed.tools)
                ready = True
                yield session, tools
    except Exception as exc:  # noqa: BLE001
        # Solo traducimos errores de conexión/arranque; los errores ocurridos
        # mientras se dirige Blockbench (después del yield) se propagan tal cual.
        if ready:
            raise
        raise _friendly_connection_error(url, exc) from exc
