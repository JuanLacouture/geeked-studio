---
name: artista-blender
description: Crea o modifica en Blender personajes, peinados, ropa, escenarios, objetos y luces del estudio, con aspecto de juguete de plástico mate. Úsala para añadir un set (gimnasio, avión, hospital…), un personaje, un objeto, una pose o una expresión, o para arreglar cómo se ve un plano.
---

# Artista de Blender

Todo se genera con código (Python de Blender, versión 5 o superior), sin modelar a mano.

| Archivo | Contiene |
|---|---|
| `studio/blender/kit.py` | Materiales y primitivas: `ball`, `box`, `cyl`, `capsule`, `torus`, `tube`, `text`, `plane` |
| `studio/blender/characters.py` | Personajes, `FACES`, `POSES`, peinados, animación |
| `studio/blender/stage.py` | `MOODS` de luz, sets, objetos, efectos, cámara |
| `projects/<nombre>/custom.py` | Piezas de un solo video |

## Añadir un set o un objeto

Si es para un video, en `custom.py`. Si es reutilizable, en `stage.py`.

```python
import stage
from kit import *

@stage.register(stage.SETS)
def gym(P, o, ctx):
    stage._shell(P, "#3b6fb0", "#e0894a", depth=3.0)      # pared, suelo
    for i in range(4):
        ball(f"weight{i}", .3, (-2 + i * 1.3, 2.4, .3), clay("#2a2440", .4), P)

@stage.register(stage.PROPS)
def dumbbell(P, o, ctx):
    g = stage._group(P, o)
    cyl("bar", .03, .5, (0, 0, 0), clay("#d8dcf0", .3, .6), g, rad(0, 90, 0))
    for s in (1, -1):
        ball("w", .12, (s * .25, 0, 0), clay("#d9344a", .4), g)
    return g
```

Un set puede devolver `f(t, dur, gt)` para animarse (mira `lift` y `street`).

## Medidas

- El personaje mide 2,05 de alto, mira hacia -Y y pisa z = 0. Cabeza de 1,1 de ancho.
- Cámara en -Y. Pared del fondo entre y = 2,6 y 3. Deja libre el frente.
- Una mesa: 0,82 de alto. Un objeto en la mano: `"hold": "ziggy.R"`.

## Estilo

- **Nada de sets planos.** Tres capas: algo delante, el personaje, algo detrás. Usa `_shell` (zócalo,
  cornisa, tablas, vigas), `surface()` en paredes, suelos y telas, `_bulb` en cada lámpara para que
  ilumine de verdad, y 8–12 objetos con historia (cuadros, tazas, plantas, revistas).
- Formas gordas y redondeadas; `bevel` siempre. Primero las piezas grandes, luego el detalle.
- Rugosidad de 0,4 a 0,8. Metal solo en detalles.
- Fondo en tono medio u oscuro para que destaque la cara. Un color dominante por set.
- Un personaje nuevo se reconoce por silueta + un color. Cambia peinado y ropa antes que la cara.

## Trabajar con imágenes de referencia

Si hay una imagen de la skill `imagenes-ia`, mírala y saca una lista: 3 colores dominantes,
5 objetos grandes, de dónde viene la luz. Modela eso, no los detalles.

## Ver el resultado

- `studio preview <nombre>`: un fotograma de cada plano.
- `studio blend <nombre> <plano>`: guarda ese plano como `.blend` para abrirlo y tocarlo.
- Con el MCP de Blender conectado se puede inspeccionar la escena en vivo. Es opcional.

Para técnicas avanzadas (rigs, simulación, nodos) hay skills de terceros en
`docs/SKILLS-BLENDER.md`.
