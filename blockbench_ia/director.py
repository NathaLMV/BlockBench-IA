"""Agente director: dirige Blockbench en vivo a través del plugin MCP.

Toma una descripción en lenguaje natural, deja que Claude construya el modelo
usando las herramientas del plugin (cubos, grupos/huesos, texturas, paint...) y, si
se pide, pinta una textura inicial sobre el mapa UV. La sesión MCP mantiene el
estado del proyecto, de modo que `refine()` ajusta el modelo ya construido.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from .mcp_client import connect_blockbench, mcp_result_to_text

DEFAULT_MODEL = "claude-opus-4-8"
MAX_ITERATIONS = 80

_BASE_CONVENTIONS = """\
Construyes modelos low-poly para Minecraft (Bedrock y Java) y Hytale, del tipo que \
se edita en Blockbench. Convenciones de geometría:

- Unidades en píxeles: 16 px = 1 bloque. El eje Y apunta hacia arriba.
- Cada cubo va de una esquina mínima [x, y, z] a [x+ancho, y+alto, z+fondo].
- Centra el modelo alrededor de X=0 y apóyalo en el suelo (base en Y=0).
- Organiza las partes articulables en grupos/huesos (cabeza, brazos, piernas...) y \
coloca el pivote de cada hueso en su articulación (el del brazo en el hombro, no en \
el centro), anidando los huesos en una jerarquía coherente.
- Usa UV de caja y coloca los UV de los distintos cubos para que NO se solapen y \
quepan dentro del tamaño de textura. Elige un tamaño de textura potencia de 2 \
suficiente para todo el despliegue (32, 64, 128...).
- Mantén un número razonable de cubos: legible y proporcionado, no excesivo.\
"""

_WORKFLOW = """\
Trabajas dentro de Blockbench mediante las herramientas (tools) disponibles. Pautas:

1. Primero inspecciona el estado actual del proyecto con las herramientas de lectura \
(lista de elementos / outliner / grupos) antes de crear o modificar nada, para no \
duplicar geometría.
2. Construye la geometría con las herramientas de creación de cubos y grupos, \
siguiendo las convenciones anteriores. Agrupa los cubos en sus huesos.
3. Descubre por ti mismo los nombres exactos de las herramientas a partir de las que \
te han sido provistas; no asumas nombres.
4. Sé eficiente: agrupa operaciones cuando puedas y evita pasos redundantes.
5. Si el destino es Hytale y existen herramientas de propiedades/formato de Hytale, \
configúralas adecuadamente.
6. Al terminar, da un resumen breve de lo que creaste (huesos, nº de cubos, tamaño \
de textura).\
"""

_TEXTURE_STEP = """\
Antes de terminar, genera una TEXTURA INICIAL para que el modelo no quede en blanco:
- Crea una textura del tamaño del despliegue UV y asígnala al modelo.
- Pinta una paleta base por región/cara con las herramientas de relleno/paint \
(fill, gradiente, formas): colores planos coherentes con lo que representa el \
modelo (p. ej. piel, metal, ropa). No hace falta detalle fino; es un punto de \
partida para refinar luego.\
"""

_NO_TEXTURE_STEP = """\
No generes textura: deja el modelo sin pintar para que el usuario lo texturice \
después.\
"""


def build_system_prompt(with_texture: bool) -> str:
    parts = [_BASE_CONVENTIONS, _WORKFLOW, _TEXTURE_STEP if with_texture else _NO_TEXTURE_STEP]
    return "\n\n".join(parts)


def _ensure_credentials() -> None:
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise RuntimeError(
            "No se encontró ANTHROPIC_API_KEY. Expórtala en el entorno o ponla en un archivo .env."
        )


class BlockbenchDirector:
    """Dirige una sesión MCP de Blockbench con Claude.

    Se construye con la `session` MCP y la lista de `tools` (en formato Anthropic)
    que entrega `connect_blockbench`.
    """

    def __init__(
        self,
        session: Any,
        tools: List[Dict[str, Any]],
        *,
        model: str = DEFAULT_MODEL,
        with_texture: bool = True,
        max_tokens: int = 16000,
        on_text=None,
    ):
        import anthropic

        _ensure_credentials()
        self._client = anthropic.AsyncAnthropic()
        self._session = session
        self._tools = tools
        self.model = model
        self.with_texture = with_texture
        self.max_tokens = max_tokens
        self._on_text = on_text or (lambda s: print(s, end="", flush=True))
        self._messages: List[Dict[str, Any]] = []

    async def _run_loop(self) -> Any:
        system = build_system_prompt(self.with_texture)
        final = None
        for _ in range(MAX_ITERATIONS):
            response = await self._client.beta.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                thinking={"type": "adaptive"},
                system=system,
                tools=self._tools,
                messages=self._messages,
            )
            final = response

            if response.stop_reason == "refusal":
                raise RuntimeError("La petición fue rechazada por seguridad. Reformula la descripción.")

            # Muestra el texto y conserva el turno completo (incluye thinking + tool_use).
            for block in response.content:
                if block.type == "text" and block.text.strip():
                    self._on_text(block.text)
            self._messages.append({"role": "assistant", "content": response.content})

            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                break

            tool_results = []
            for tu in tool_uses:
                try:
                    result = await self._session.call_tool(tu.name, tu.input or {})
                    text, is_error = mcp_result_to_text(result)
                except Exception as exc:  # noqa: BLE001
                    text, is_error = f"Error al ejecutar la herramienta: {exc}", True
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": text,
                        "is_error": is_error,
                    }
                )
            self._messages.append({"role": "user", "content": tool_results})
        return final

    async def generate(self, prompt: str) -> Any:
        """Construye un modelo nuevo en Blockbench a partir de una descripción."""
        self._messages.append(
            {"role": "user", "content": f"Crea este modelo en Blockbench:\n\n{prompt}"}
        )
        return await self._run_loop()

    async def refine(self, instruction: str) -> Any:
        """Ajusta el modelo ya construido en la sesión actual."""
        self._messages.append(
            {
                "role": "user",
                "content": (
                    "Ajusta el modelo actual de Blockbench (inspecciona primero su estado "
                    f"con las herramientas de lectura):\n\n{instruction}"
                ),
            }
        )
        return await self._run_loop()


async def direct_blockbench(
    prompt: str,
    *,
    mcp_url: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    with_texture: bool = True,
    refinements: Optional[List[str]] = None,
    on_text=None,
) -> None:
    """Conecta al plugin, genera (y opcionalmente refina) el modelo en una sesión."""
    from .mcp_client import DEFAULT_MCP_URL

    url = mcp_url or DEFAULT_MCP_URL
    async with connect_blockbench(url) as (session, tools):
        director = BlockbenchDirector(
            session, tools, model=model, with_texture=with_texture, on_text=on_text
        )
        await director.generate(prompt)
        for step in refinements or []:
            await director.refine(step)
