"""Agente que convierte una descripción en lenguaje natural en geometría 3D.

Usa Claude (Opus 4.8 por defecto) con salida estructurada para diseñar el modelo,
y permite refinarlo de forma iterativa manteniendo el contexto.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from .model import normalize_model
from .schema import GeneratedModel

DEFAULT_MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """\
Eres un artista 3D experto en modelos low-poly para Minecraft (Bedrock y Java) y \
Hytale, del tipo que se construye en Blockbench.

Diseñas modelos como una jerarquía de huesos (bones) articulables, cada uno con \
una o más cajas (cubos). Sigue SIEMPRE estas convenciones:

- Unidades: píxeles, donde 16 píxeles = 1 bloque. El eje Y apunta hacia arriba.
- `origin` de un cubo es su esquina MÍNIMA (menor X, Y, Z); `size` es [ancho_x, \
alto_y, fondo_z]. El cubo va de `origin` a `origin + size`.
- Centra el modelo alrededor de X=0 y apóyalo en el suelo (Y=0 en la base).
- Usa huesos para las partes articulables (cabeza, brazos, piernas...) y coloca \
el `pivot` de cada hueso en su articulación (p. ej. el pivot de un brazo va en \
el hombro, no en el centro del brazo).
- Enlaza los huesos por nombre con el campo `parent`. Los huesos raíz llevan \
parent = null. No crees ciclos.
- UV de caja: cada cubo tiene un desplazamiento `uv` = [u, v]. Una caja de \
tamaño [sx, sy, sz] ocupa una región de (2*sz + 2*sx) de ancho por (sz + sy) de \
alto a partir de [u, v]. Coloca los UV de los distintos cubos para que NO se \
solapen y quepan dentro de texture_width x texture_height.
- Elige texture_width y texture_height como potencias de 2 suficientes para todo \
el despliegue UV (p. ej. 32, 64, 128).

Diseña geometría limpia, simétrica cuando corresponda y proporcionada. Mantén un \
número razonable de cubos (legible, no excesivo). Devuelve únicamente la \
estructura del modelo solicitada.\
"""


def _build_client():
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Falta la dependencia 'anthropic'. Instala con: pip install -r requirements.txt"
        ) from exc

    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise RuntimeError(
            "No se encontró ANTHROPIC_API_KEY. Expórtala en el entorno o ponla en un archivo .env."
        )
    return anthropic.Anthropic()


class ModelAgent:
    """Agente con estado para generar y refinar modelos manteniendo el contexto."""

    def __init__(self, model: str = DEFAULT_MODEL, max_tokens: int = 16000):
        self.model = model
        self.max_tokens = max_tokens
        self._client = _build_client()
        self._messages: List[Dict[str, Any]] = []

    def _call(self) -> Dict[str, Any]:
        response = self._client.messages.parse(
            model=self.model,
            max_tokens=self.max_tokens,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            messages=self._messages,
            output_format=GeneratedModel,
        )
        if getattr(response, "stop_reason", None) == "refusal":
            raise RuntimeError("La petición fue rechazada por seguridad. Reformula la descripción.")
        parsed = response.parsed_output
        if parsed is None:
            raise RuntimeError("El modelo no devolvió una estructura válida; intenta de nuevo.")
        # Conserva el turno del asistente para poder refinar con contexto.
        self._messages.append({"role": "assistant", "content": parsed.model_dump_json()})
        return normalize_model(parsed)

    def generate(self, prompt: str) -> Dict[str, Any]:
        """Genera un modelo nuevo a partir de una descripción."""
        self._messages.append(
            {"role": "user", "content": f"Diseña este modelo 3D:\n\n{prompt}"}
        )
        return self._call()

    def refine(self, instruction: str) -> Dict[str, Any]:
        """Refina el último modelo generado siguiendo una instrucción de cambio."""
        if not self._messages:
            raise RuntimeError("No hay un modelo previo que refinar; llama antes a generate().")
        self._messages.append(
            {"role": "user", "content": f"Ajusta el modelo anterior:\n\n{instruction}"}
        )
        return self._call()


def generate_model(
    prompt: str,
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 16000,
    refinements: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Función de conveniencia: genera (y opcionalmente refina) un modelo de una vez."""
    agent = ModelAgent(model=model, max_tokens=max_tokens)
    result = agent.generate(prompt)
    for step in refinements or []:
        result = agent.refine(step)
    return result
