# BlockBench-IA

Agente de IA que **crea modelos 3D para Minecraft (Bedrock / Java) y Hytale**, listos
para abrir en [Blockbench](https://www.blockbench.net/). Describe lo que quieres en
lenguaje natural y el agente diseña la geometría (huesos articulables + cubos) usando
Claude, y la exporta al formato de cada plataforma.

## ¿Cómo funciona?

```
descripción en lenguaje natural
      │
      ▼
  Claude (Opus 4.8, salida estructurada)  ──►  modelo canónico (huesos + cubos)
      │
      ▼
  exportadores por plataforma
      ├─ Blockbench  → .bbmodel
      ├─ MC Bedrock  → .geo.json   (format_version 1.16.0)
      ├─ MC Java     → .json       (modelo de bloque/objeto)
      └─ Hytale      → .hytale.json + .hytale.bbmodel
```

El **modelo canónico** usa convenciones estilo Bedrock (16 px = 1 bloque, eje Y hacia
arriba, `origin` = esquina mínima de cada cubo) y es la fuente única desde la que se
generan todos los formatos.

## Instalación

```bash
pip install -r requirements.txt
cp .env.example .env        # y pon tu ANTHROPIC_API_KEY
```

Necesitas una clave de API de Anthropic en `ANTHROPIC_API_KEY` (variable de entorno o
archivo `.env`).

## Uso

### Generar un modelo con IA

```bash
python -m blockbench_ia "un robot pequeño y amistoso" \
    --platforms bedrock java hytale bbmodel \
    --out ./output
```

Refinamiento iterativo (se puede repetir `--refine`, mantiene el contexto):

```bash
python -m blockbench_ia "un dragón" \
    --refine "hazle las alas más grandes" \
    --refine "añade cuernos en la cabeza"
```

Opciones útiles:

| Opción              | Descripción                                                        |
| ------------------- | ------------------------------------------------------------------ |
| `--platforms`       | `bedrock`, `java`, `hytale`, `bbmodel` (por defecto: todas).        |
| `--out`             | Carpeta de salida (por defecto `./output`).                        |
| `--name`            | Nombre base de los archivos (por defecto, el nombre del modelo).   |
| `--model`           | ID del modelo de Claude (por defecto `claude-opus-4-8`).           |
| `--refine`          | Instrucción de cambio sobre el modelo anterior (repetible).        |
| `--save-canonical`  | Guarda también el modelo canónico como `<nombre>.canonical.json`.  |
| `--from-json`       | Exporta desde un canónico ya guardado **sin** llamar a la API.     |

### Exportar sin IA (offline)

Si ya tienes un modelo canónico (por ejemplo `examples/robot.canonical.json`), puedes
exportarlo directamente sin consumir API:

```bash
python -m blockbench_ia --from-json examples/robot.canonical.json \
    --platforms bedrock bbmodel --out ./output --name robot
```

### Desde código

```python
from blockbench_ia import ModelAgent
from blockbench_ia.exporters import to_bedrock, to_bbmodel

agent = ModelAgent()                      # usa claude-opus-4-8
modelo = agent.generate("una espada mágica")
modelo = agent.refine("hazla más larga")  # refina manteniendo el contexto

geo = to_bedrock(modelo)                  # dict listo para volcar a .geo.json
bb  = to_bbmodel(modelo, fmt="bedrock")   # dict listo para volcar a .bbmodel
```

## Importar en Blockbench

- **`.bbmodel`** → `File ▸ Open Model` (formato nativo de Blockbench).
- **`.geo.json`** → `File ▸ Import ▸ Bedrock Model`.
- **`.json` (Java)** → `File ▸ Import ▸ Java Block/Item Model`.
- **`.hytale.bbmodel`** → `File ▸ Open Model` (formato genérico editable).

Los modelos se generan **sin textura**: abre el modelo en Blockbench, crea una textura
del tamaño indicado (`texture_width` × `texture_height`) y píntala sobre el mapa UV ya
desplegado.

## Notas y limitaciones

- **Minecraft Java**: los modelos de bloque/objeto son estáticos (sin huesos
  articulables) y Minecraft limita las coordenadas al rango `-16..32` por elemento. El
  exportador aplana los cubos y avisa en el propio archivo si alguno se sale de rango.
  Funciona mejor con modelos del tamaño de un bloque.
- **Hytale**: no existe (todavía) un esquema de modelo oficial y público. El exportador
  produce una representación genérica de huesos/cubos (`.hytale.json`) y un `.bbmodel`
  genérico editable. Si Hytale publica un formato oficial, basta con adaptar
  `blockbench_ia/exporters/hytale.py`: el modelo canónico ya contiene toda la
  información necesaria.

## Estructura del proyecto

```
blockbench_ia/
├── agent.py            # agente Claude (generate / refine)
├── schema.py           # esquema de salida estructurada (Pydantic)
├── model.py            # normalización del modelo canónico
├── cli.py              # interfaz de línea de comandos
└── exporters/
    ├── bedrock.py      # → .geo.json
    ├── java.py         # → .json (bloque/objeto)
    ├── bbmodel.py      # → .bbmodel (bedrock / free)
    ├── hytale.py       # → .hytale.json
    └── _uv.py          # mapeo UV de caja compartido
examples/
└── robot.canonical.json
```
