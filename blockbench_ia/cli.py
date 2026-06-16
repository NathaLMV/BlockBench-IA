"""Interfaz de línea de comandos de BlockBench-IA.

Ejemplos:
  # Generar con IA y exportar a todas las plataformas
  python -m blockbench_ia "un robot pequeño y amistoso" --platforms bedrock java hytale bbmodel

  # Exportar desde un modelo canónico ya guardado (sin llamar a la API)
  python -m blockbench_ia --from-json modelo.json --platforms bedrock
"""

from __future__ import annotations

import argparse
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
    p.add_argument(
        "--platforms",
        nargs="+",
        choices=PLATFORMS,
        default=list(PLATFORMS),
        help="Plataformas de exportación (por defecto: todas).",
    )
    p.add_argument("--out", default="output", help="Carpeta de salida (por defecto: ./output).")
    p.add_argument("--name", help="Nombre base de los archivos (por defecto: el del modelo).")
    p.add_argument("--model", default="claude-opus-4-8", help="ID del modelo de Claude a usar.")
    p.add_argument(
        "--refine",
        action="append",
        default=[],
        metavar="INSTRUCCIÓN",
        help="Instrucción de refinamiento (se puede repetir).",
    )
    p.add_argument(
        "--from-json",
        metavar="ARCHIVO",
        help="Exporta desde un modelo canónico JSON sin llamar a la API.",
    )
    p.add_argument(
        "--save-canonical",
        action="store_true",
        help="Guarda también el modelo canónico generado como <nombre>.canonical.json.",
    )
    return p


def main(argv: List[str] | None = None) -> int:
    _load_dotenv()
    args = build_parser().parse_args(argv)

    # 1) Obtener el modelo canónico: desde JSON o generándolo con IA.
    if args.from_json:
        try:
            with open(args.from_json, encoding="utf-8") as fh:
                model = normalize_model(json.load(fh))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Error al cargar el JSON: {exc}", file=sys.stderr)
            return 2
    else:
        if not args.prompt:
            print("Debes indicar una descripción o usar --from-json. Usa -h para ayuda.", file=sys.stderr)
            return 2
        try:
            from .agent import generate_model

            print(f"Generando modelo con {args.model}…", file=sys.stderr)
            model = generate_model(
                args.prompt,
                model=args.model,
                refinements=args.refine,
            )
        except RuntimeError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    base = slug(args.name) if args.name else model["name"]

    # 2) Guardar opcionalmente el modelo canónico.
    if args.save_canonical and not args.from_json:
        os.makedirs(args.out, exist_ok=True)
        canon_path = os.path.join(args.out, base + ".canonical.json")
        with open(canon_path, "w", encoding="utf-8") as fh:
            json.dump(model, fh, indent=2, ensure_ascii=False)
        print(f"  modelo canónico -> {canon_path}", file=sys.stderr)

    # 3) Exportar.
    written = _write_outputs(model, args.platforms, args.out, base)

    n_cubes = sum(len(b["cubes"]) for b in model["bones"])
    print(f"Modelo '{model['name']}': {len(model['bones'])} huesos, {n_cubes} cubos.", file=sys.stderr)
    for path in written:
        print(f"  -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
