"""Verificación local sin Blockbench ni API:

  - conexión MCP contra el stub (listar + llamar herramienta),
  - mensaje de error amigable cuando no hay servidor,
  - validez de clients/mcp.json,
  - exportación offline desde el modelo canónico de ejemplo.

Uso: python tests/verify.py [url_stub]
"""

import asyncio
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from blockbench_ia.mcp_client import connect_blockbench, mcp_result_to_text  # noqa: E402


async def check_stub(url: str) -> None:
    async with connect_blockbench(url) as (session, tools):
        names = {t["name"] for t in tools}
        assert "add_cube" in names and "list_outliner" in names, names
        # Cada tool trae su esquema de entrada.
        add = next(t for t in tools if t["name"] == "add_cube")
        assert add["input_schema"].get("type") == "object", add["input_schema"]
        result = await session.call_tool(
            "add_cube", {"name": "cabeza", "origin": [-4, 0, -4], "size": [8, 8, 8]}
        )
        text, is_error = mcp_result_to_text(result)
        assert not is_error and "cabeza" in text, (text, is_error)
        print(f"  [ok] conexion MCP: {len(tools)} tools, call_tool -> {text!r}")


async def check_no_server() -> None:
    try:
        async with connect_blockbench("http://127.0.0.1:5999/bb-mcp"):
            raise AssertionError("Debería haber fallado: no hay servidor en ese puerto.")
    except RuntimeError as exc:
        assert "No se pudo conectar" in str(exc), str(exc)
        print("  [ok] error amigable cuando no hay servidor")


def check_config() -> None:
    with open(os.path.join(ROOT, "clients", "mcp.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    assert cfg["mcpServers"]["blockbench"]["url"].endswith("/bb-mcp"), cfg
    print("  [ok] clients/mcp.json valido")


def check_offline_export() -> None:
    from blockbench_ia.exporters import EXPORTERS
    from blockbench_ia.model import normalize_model

    with open(os.path.join(ROOT, "examples", "robot.canonical.json"), encoding="utf-8") as fh:
        model = normalize_model(json.load(fh))
    for platform in EXPORTERS:
        for _suffix, content in EXPORTERS[platform](model):
            json.dumps(content)  # serializa -> JSON válido
    print("  [ok] exportadores offline (bedrock/java/bbmodel/hytale) producen JSON valido")


async def main() -> int:
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3999/mcp"
    print("Verificando BlockBench-IA:")
    check_config()
    check_offline_export()
    await check_no_server()
    await check_stub(url)
    print("TODO OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
