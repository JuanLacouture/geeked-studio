# Formato de storyboard.json

```jsonc
{
  "title": "…", "fps": 30,
  "voice": {"engine": "kokoro", "voice": "bm_george", "speed": 1.25, "gap": 0.06},
  "music": {"bpm": 123.5},            // "file", "start", "gain_db", "off"
  "cast":  { "ziggy": { … } },
  "beats": [ { … } ]
}
```

## beats: una frase cada uno

| Campo | Qué hace |
|---|---|
| `say` | Texto. `\|` corta el plano, `*rojo*`, `_amarillo_` |
| `shots` | Un plano por cada segmento de `say` |
| `hold` | En vez de `say`: segundos de plano mudo |
| `speaker` | Personaje que habla: mueve su boca y usa su voz |
| `pause` / `before` | Silencio después / antes, en segundos |
| `caption` | `"yellow"` pone toda la frase en amarillo |
| `voice` | Cambia la voz solo en esta frase |

## shots: un plano

`set`, `set_options` y `mood` se **heredan** del plano anterior si no se ponen.

| Campo | Valores |
|---|---|
| `set` | `room`, `kitchen`, `office`, `lift`, `classroom`, `bar`, `street`, `flat` (salón), `porch` (puerta de casa), `void` |
| `mood` | `normal`, `day`, `night`, `cold`, `sad`, `hype` |
| `actors` | Lista de actores (abajo) |
| `props` | `table`, `desk`, `chair`, `balloon`, `cake`, `mug`, `phone`, `sign`, `mic`, `pizza_box`, `hand`, `ball_prop`, `box_prop` |
| `cam` | Cámara (abajo) |
| `fx` | `confetti`, `impact`, `smoke` |
| `hud` | Texto amarillo arriba |
| `music` | `"low"` bajo la voz, `"up"` al frente, `"stop"` silencio. Sin ponerlo: `up` en `hype`, `low` en el resto |
| `energy` | Multiplica la luz (1 por defecto) |

## actors

```json
{"id": "ziggy", "at": [0, 0], "face": ["geeked", "shock"], "pose": "idle", "red": [0.1, 1]}
```

| Campo | Qué hace |
|---|---|
| `at` / `to` | Posición `[x, y, z]` y destino. x: derecha, y: hacia el fondo. Si se mueve, camina |
| `path` | Varios puntos `[[x, y], …]` en vez de `to`. Úsalo para pasar por una puerta |
| `leave` | Cuándo empieza a andar (0–1) |
| `touch` | `true` si debe tocar a otro: el control de choques lo ignora |
| `travel` | Parte del plano que dura el movimiento (1) |
| `yaw` | Giro del cuerpo en grados. 180 = de espaldas |
| `face` | `geeked`, `neutral`, `focus`, `suspicious`, `shock`, `wide`, `hype`, `happy`, `closed`, `angry`, `sad` |
| `pose` | `idle`, `hands_up`, `one_up`, `point`, `hold`, `hold_one`, `shush`, `think`, `shrug`, `crossed`, `wheel`, `press`, `press_l`, `clap`, `sit`, `sit_hold` |
| `turn` | Momento del cambio (0–1) cuando `face`, `pose` o `look` llevan dos valores |
| `look` | Mirada `[x, y]` de -1 a 1 |
| `head` | `[giro, inclinar arriba, ladear]` en grados |
| `red` | Rojo de los ojos, 0–1 |
| `lid` | Párpado: 1 abierto, 0 a medias, -1 cerrado |
| `anim` | `dance`, `nod`, `shake`, `tremble`, `jump`, `pop`, `lie`, `float`, `wave`, `clap`, `walk`, `slide`. Se suman con `+` |
| `tears` | `true` para llorar |
| `life` | Movimiento constante del cuerpo (1,55 por defecto). Baja a 0,6 para alguien tenso o inquietante, nunca a 0 |

`head`, `red`, `lid` y `yaw` aceptan `[desde, hasta]` y se animan solos.

## cam

```json
{"type": "close", "on": "ziggy", "push": 0.2, "orbit": [-8, 0], "tilt": 5}
```

| Campo | Qué hace |
|---|---|
| `type` | `wide`, `medium`, `close`, `xclose`, `low`, `top`, `two`, `insert`, `pov`, `over` |
| `on` | A quién sigue (uno o lista) |
| `at` | O un punto fijo `[x, y, z]`, para insertos |
| `push` | Cuánto se acerca (0,10) |
| `orbit` | Giro alrededor, en grados `[desde, hasta]` |
| `dist`, `height`, `lens`, `offset`, `tilt`, `fstop` | Ajustes finos |
| `shake`, `shake_at`, `decay` | Temblor: fuerza, inicio, caída |

## cast

```json
"ziggy": {"skin": "tan", "hair": "beanie", "outfit": "hoodie", "top_color": "#22a39a", "red": 1, "face": "geeked"}
```

| Campo | Valores |
|---|---|
| `skin` | `deep`, `brown`, `tan`, `light`, `pale`, `green`, `blue` o un color `#rrggbb` |
| `hair` | `curls`, `locs`, `crop`, `bun`, `spiky`, `long`, `beanie`, `bald` |
| `outfit` | `hoodie`, `suit`, `cardigan`, `plain` |
| `extras` | `glasses`, `moustache`, `cap`, `helmet` |
| Colores | `hair_color`, `top_color`, `legs_color`, `shoe_color`, `hat_color`, `tie_color`, `iris_color`, `glasses_color` |
| Otros | `scale`, `width`, `eye`, `brow`, `red`, `face`, `voice`, `life` |
| `kind` | Actor que no es una persona (paraguas, marco…). Se define en `custom.py` con `characters.KINDS["nombre"] = Clase`. La clase necesita `root`, `hips`, `hands` y `pose(a, t, dur, voice, gt, bpm)` |

En `props`, `"sway": 1` mantiene vivo un objeto suelto: se balancea y rebota con la música.

## Que nadie atraviese nada

- Separa a los personajes al menos 1,5 (con brazos arriba, 1,7 en total contando la profundidad).
- El hueco del ascensor (`lift`) y el de la puerta (`porch`) están en x = 0: entra por el centro con `path`.
- `studio audit <nombre>` revisa la geometría real de cada plano y dice quién choca y cuándo.
- Para sujetar con las dos manos: `"hold": "driver.chest"`. Con una: `"hold": "ziggy.R"`.

## Opciones de algunos sets

- `room`: `wall`, `floor`, `image`, `lamps`, `lights`
- `lift`: `floor` (texto), `floor_color`, `door` (0–1 o `[0, 1]`), `beyond` (otro set), `lit` (botón), `buttons`
- `office`: `party`, `banner` · `classroom`: `board` · `street`: `speed` · `void`: `color`
