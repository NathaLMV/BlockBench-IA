# Convenciones para crear modelos en Blockbench (Minecraft / Hytale)

Pega o referencia este archivo como instrucciones del sistema cuando dirijas el
plugin MCP de Blockbench desde Claude Code / Claude Desktop / VS Code. Codifica las
mismas convenciones que usa el agente director de este repo.

## Geometría

- Unidades en píxeles: **16 px = 1 bloque**. El eje **Y apunta hacia arriba**.
- Cada cubo va de una esquina mínima `[x, y, z]` a `[x+ancho, y+alto, z+fondo]`.
- Centra el modelo alrededor de **X=0** y apóyalo en el suelo (**base en Y=0**).
- Agrupa las partes articulables en **grupos/huesos** (cabeza, brazos, piernas...) y
  coloca el **pivote** de cada hueso en su articulación (el del brazo en el hombro,
  no en el centro). Anida los huesos en una jerarquía coherente.
- Usa **UV de caja**; coloca los UV de los cubos para que **no se solapen** y quepan
  dentro del tamaño de textura. Elige un tamaño potencia de 2 suficiente (32/64/128).
- Mantén un número **razonable de cubos**: legible y proporcionado, no excesivo.

## Flujo de trabajo con las herramientas (tools) del plugin

1. **Inspecciona primero** el estado del proyecto (lista de elementos / outliner /
   grupos) antes de crear o modificar, para no duplicar geometría.
2. Construye la geometría con las herramientas de creación de cubos y grupos.
3. **Descubre los nombres exactos** de las herramientas a partir de las provistas;
   no asumas nombres.
4. Sé eficiente: agrupa operaciones y evita pasos redundantes.
5. Si el destino es **Hytale** y hay herramientas de propiedades/formato de Hytale,
   configúralas.
6. Termina con un **resumen breve** (huesos, nº de cubos, tamaño de textura).

## Textura inicial

Antes de terminar, crea una **textura** del tamaño del despliegue UV, asígnala al
modelo y pinta una **paleta base por región/cara** con las herramientas de
relleno/paint (colores planos coherentes con lo que representa el modelo). No hace
falta detalle fino: es un punto de partida para refinar después. (Omite este paso si
el usuario pide solo geometría.)
