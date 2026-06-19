# BlockBench-IA

Agente de IA que **crea modelos 3D para Minecraft (Bedrock / Java) y Hytale** directamente
**dentro de [Blockbench](https://www.blockbench.net/)**. Describe lo que quieres en lenguaje
natural y Claude construye el modelo en vivo en tu proyecto abierto —huesos, cubos y una
textura inicial— dirigiendo el [plugin MCP de Blockbench](https://github.com/jasonjgardner/blockbench-mcp-plugin)
de jasonjgardner.

```
descripción en lenguaje natural
        │
        ▼
  agente director (Claude Opus 4.8)
        │  cliente MCP local
        ▼
  plugin MCP de Blockbench  ──►  el modelo aparece y se edita EN VIVO en Blockbench
        (cubos, grupos/huesos, texturas, paint, Hytale…)
```

> El plugin expone un servidor **local** (`http://localhost:3000/bb-mcp`). Por eso nos
> conectamos con un **cliente MCP local** y la clave de API de Anthropic se queda en tu
> máquina (no viaja al cliente).

## Requisitos

- **Blockbench** (versión de escritorio).
- **Python ≥ 3.10** y las dependencias: `pip install -r requirements.txt`.
- Una clave de API de Anthropic en `ANTHROPIC_API_KEY` (variable de entorno o archivo `.env`).

## Puesta en marcha

1. **Instala el plugin MCP en Blockbench**: `File ▸ Plugins ▸ Load Plugin from URL` y pega:
   ```
   https://jasonjgardner.github.io/blockbench-mcp-plugin/mcp.js
   ```
2. **Activa el servidor MCP** y revisa el puerto/endpoint en
   `Settings ▸ General ▸ MCP Server Port / MCP Server Endpoint` (por defecto
   `3000` y `/bb-mcp`).
3. Deja Blockbench abierto con un proyecto (nuevo o existente).
4. Instala las dependencias y configura tu clave:
   ```bash
   pip install -r requirements.txt
   cp .env.example .env        # y pon tu ANTHROPIC_API_KEY
   ```

## Uso

### Crear en vivo dentro de Blockbench (modo principal)

```bash
python -m blockbench_ia "un golem de piedra musgoso"
```

El modelo se construye en el proyecto abierto y se pinta una textura inicial. Opciones:

| Opción            | Descripción                                                            |
| ----------------- | ---------------------------------------------------------------------- |
| `--refine "..."`  | Ajusta el modelo ya construido (repetible, mantiene la sesión).        |
| `--no-texture`    | Solo geometría, sin pintar textura.                                    |
| `--mcp-url URL`   | URL del servidor MCP (def. `http://localhost:3000/bb-mcp`).            |
| `--model ID`      | Modelo de Claude (def. `claude-opus-4-8`).                             |

```bash
python -m blockbench_ia "un dragón" \
    --refine "hazle las alas más grandes" \
    --refine "añade cuernos en la cabeza"
```

### Dirigirlo desde Claude Code / Claude Desktop / VS Code (alternativa)

Si prefieres usar tu cliente de IA en vez de nuestro orquestador, conéctalo al mismo
servidor MCP con las configuraciones de `clients/`:

- **Claude Code / VS Code**: usa `clients/mcp.json` (servidor HTTP a `http://localhost:3000/bb-mcp`).
- **Claude Desktop**: usa el bloque de `clients/claude_desktop_config.snippet.json`
  (proxy `mcp-remote`, requiere Node.js).
- Carga `clients/BLOCKBENCH_SKILL.md` como instrucciones para que el modelo siga las
  convenciones de Minecraft/Hytale y texturice.

### Exportar a archivos (sin Blockbench abierto)

Vía secundaria offline, por si quieres archivos en vez de construir en vivo:

```bash
# Generar con IA y exportar (.bbmodel/.geo.json/Java/Hytale)
python -m blockbench_ia "un robot pequeño" --export --platforms bedrock java bbmodel hytale

# Exportar desde un modelo canónico ya guardado (sin llamar a la API)
python -m blockbench_ia --from-json examples/robot.canonical.json --platforms bedrock --name robot
```

Luego importa en Blockbench: `.bbmodel` con `File ▸ Open Model`; `.geo.json` con
`File ▸ Import ▸ Bedrock Model`; `.json` (Java) con `File ▸ Import ▸ Java Block/Item Model`.

## Verificación local

`tests/verify.py` comprueba la capa MCP contra un servidor de prueba (sin Blockbench ni
API), valida la config de cliente y los exportadores offline:

```bash
python tests/stub_server.py 3999 &        # servidor MCP de prueba
python tests/verify.py http://127.0.0.1:3999/mcp
```

La prueba **end-to-end real** (construir en Blockbench) requiere Blockbench abierto con el
plugin y su servidor activos en tu equipo.

## Notas y limitaciones

- **Servidor local**: el conector `mcp_servers` por URL de la API de Anthropic no alcanza
  `localhost`; por eso usamos un cliente MCP local. Mantén Blockbench abierto mientras
  generas.
- **Textura inicial**: se pinta con las herramientas de relleno/paint del plugin, así que
  es una base de colores planos para refinar luego, no arte final.
- **Hytale**: el agente configura propiedades/formato de Hytale si el plugin expone esas
  herramientas (el plugin incluye soporte específico de Hytale).
- **Java offline**: los modelos de bloque son estáticos y Minecraft limita las coordenadas
  a `-16..32` por elemento; el exportador avisa si algún cubo se sale de rango.

## Estructura del proyecto

```
blockbench_ia/
├── director.py         # agente que dirige Blockbench en vivo vía MCP (modo principal)
├── mcp_client.py       # conexión al servidor MCP del plugin (Streamable HTTP)
├── agent.py            # generación de modelo por IA para exportar a archivos (offline)
├── schema.py           # esquema de salida estructurada (vía offline)
├── model.py            # normalización del modelo canónico
├── cli.py              # interfaz de línea de comandos
└── exporters/          # .bbmodel / .geo.json / Java / Hytale (vía offline)
clients/                # configs para Claude Code/Desktop/VS Code + skill de convenciones
examples/               # modelo canónico de ejemplo
tests/                  # servidor MCP de prueba + verificación
```

## Créditos

El soporte de creación en vivo se apoya en el
[Blockbench MCP plugin](https://github.com/jasonjgardner/blockbench-mcp-plugin) de
jasonjgardner.
