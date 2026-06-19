"""Interfaz de línea de comandos de BlockBench-IA.

Tres modos:

  1) En vivo (por defecto) — dirige Blockbench a través del plugin MCP:
       python -m blockbench_ia "un robot pequeño" [--mcp-url URL] [--no-texture] [--refine "..."]

  2) Generar archivos con IA y exportarlos (sin Blockbench abierto):
       python -m blockbench_ia "un robot" --export --platforms bedrock java

  3) Exportar desde un modelo canónico ya guardado (sin API):
       python -m blockbench_ia --from-json modelo.json --platforms bedrock
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from typing import Any, Dict, List

from .exporters import EXPORTERS, PLATFORMS
from .model import normalize_model, slug


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass  # dotenv es opcional


def _write_outputs(model: Dict[str, Any], platforms: List[str], out_dir: str, base: str) -> List[str]:
    os.makedirs(out_dir, exist_ok=True)
    written: List[str] = []
    for platform in platforms:
        for suffix, content in EXPORTERS[platform](model):
            path = os.path.join(out_dir, base + suffix)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(content, fh, indent=2, ensure_ascii=False)
            written.append(path)
    return written


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="blockbench_ia",
        description="Agente que crea modelos para Minecraft (Bedrock/Java) y Hytale en Blockbench.",
    )
    p.add_argument("prompt", nargs="?", help="Descripción en lenguaje natural del modelo a crear.")
    p.add_argument("--model", default="claude-opus-4-8", help="ID del modelo de Claude a usar.")
    p.add_argument(
        "--refine",
        action="append",
        default=[],
        metavar="INSTRUCCIÓN",
        help="Instrucción de refinamiento (repetible).",
    )

    live = p.add_argument_group("modo en vivo (por defecto)")
    live.add_argument(
        "--mcp-url",
        help="URL del servidor MCP del plugin de Blockbench (def. http://localhost:3000/bb-mcp).",
    )
    live.add_argument(
        "--no-texture",
        action="store_true",
        help="No generar textura inicial; solo geometría.",
    )

    offline = p.add_argument_group("modos de archivo (sin Blockbench abierto)")
    offline.add_argument(
        "--export",
        action="store_true",
        help="Genera el modelo con IA y EXPORTA archivos en vez de dirigir Blockbench.",
    )
    offline.add_argument(
        "--from-json",
        metavar="ARCHIVO",
        help="Exporta desde un modelo canónico JSON sin llamar a la API.",
    )
    offline.add_argument(
        "--platforms",
        nargs="+",
        choices=PLATFORMS,
        default=list(PLATFORMS),
        help="Plataformas de exportación (por defecto: todas).",
    )
    offline.add_argument("--out", default="output", help="Carpeta de salida (por defecto: ./output).")
    offline.add_argument("--name", help="Nombre base de los archivos (por defecto: el del modelo).")
    offline.add_argument(
        "--save-canonical",
        action="store_true",
        help="Con --export, guarda también el modelo canónico como <nombre>.canonical.json.",
    )
    return p


def _run_offline_export(args) -> int:
    """Modos --from-json y --export (generación/exportación de archivos)."""
    if args.from_json:
        try:
            with open(args.from_json, encoding="utf-8") as fh:
                model = normalize_model(json.load(fh))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Error al cargar el JSON: {exc}", file=sys.stderr)
            return 2
    else:  # --export
        if not args.prompt:
            print("Debes indicar una descripción para --export.", file=sys.stderr)
            return 2
        try:
            from .agent import generate_model

            print(f"Generando modelo con {args.model}…", file=sys.stderr)
            model = generate_model(args.prompt, model=args.model, refinements=args.refine)
        except RuntimeError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    base = slug(args.name) if args.name else model["name"]

    if args.save_canonical and not args.from_json:
        os.makedirs(args.out, exist_ok=True)
        canon_path = os.path.join(args.out, base + ".canonical.json")
        with open(canon_path, "w", encoding="utf-8") as fh:
            json.dump(model, fh, indent=2, ensure_ascii=False)
        print(f"  modelo canónico -> {canon_path}", file=sys.stderr)

    written = _write_outputs(model, args.platforms, args.out, base)
    n_cubes = sum(len(b["cubes"]) for b in model["bones"])
    print(f"Modelo '{model['name']}': {len(model['bones'])} huesos, {n_cubes} cubos.", file=sys.stderr)
    for path in written:
        print(f"  -> {path}")
    return 0


def _run_live(args) -> int:
    """Modo por defecto: dirige Blockbench en vivo vía MCP."""
    if not args.prompt:
        print(
            "Debes indicar una descripción. Ej:\n"
            '  python -m blockbench_ia "un robot pequeño"\n'
            "Usa -h para ver todas las opciones.",
            file=sys.stderr,
        )
        return 2
    try:
        from .director import direct_blockbench

        print(
            f"Conectando a Blockbench y dirigiendo con {args.model}…\n",
            file=sys.stderr,
        )
        asyncio.run(
            direct_blockbench(
                args.prompt,
                mcp_url=args.mcp_url,
                model=args.model,
                with_texture=not args.no_texture,
                refinements=args.refine,
            )
        )
        print("\nListo.", file=sys.stderr)
        return 0
    except RuntimeError as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        return 1


def main(argv: List[str] | None = None) -> int:
    _load_dotenv()
    args = build_parser().parse_args(argv)

    if args.from_json or args.export:
        return _run_offline_export(args)
    return _run_live(args)


if __name__ == "__main__":
    raise SystemExit(main())
