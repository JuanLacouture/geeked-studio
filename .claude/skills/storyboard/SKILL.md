---
name: storyboard
description: Convierte un guion en storyboard.json, el archivo que dirige cámara, personajes, luz, subtítulos, efectos y música del video. Úsala para planificar planos, cambiar encuadres, expresiones, luces o ritmo, o arreglar errores del storyboard.
---

# Storyboard

Referencia de todos los campos: `docs/STORYBOARD.md`. Ejemplo completo:
`projects/demo-ascensor/storyboard.json`.

## Cómo pensar cada frase

1. ¿Qué **pasa**? → inserto o plano medio.
2. ¿Quién lo **procesa**? → primer plano de su cara.
3. ¿Hay que saber **dónde** estamos? → plano general, solo al llegar a un sitio.

Causa → reacción. Pon `|` en la palabra donde cambia el foco.

## Reglas de dirección

- Un plano por segmento. Ninguno de más de 3,2 s ni dos encuadres iguales seguidos.
- `push` de 0,10 a 0,16 por defecto; 0,25 en el gancho y en el giro; 0,05 en el chiste seco.
- El cambio de cara (`"face": ["geeked", "shock"]`) cae sobre la palabra clave: ajusta `turn`.
- Primero la mirada, luego la cabeza.
- `mood: "hype"` solo en picos y siempre con salida brusca (`"music": "stop"` + `scratch`).
- **Ojos rojos**: `red: 1` en el protagonista. Anímalo (`[0.1, 1]`) una o dos veces por video,
  nunca en todos los planos. El resto del reparto, 0.
- Tras un remate, `pause` de 0,3 a 0,6.
- Primer y último plano con el mismo encuadre: hace el bucle.

## Comprobar

`studio check <nombre>` valida nombres y encuadres. `studio voice <nombre>` da la duración real.
`studio preview <nombre>` dibuja un fotograma por plano: **míralo siempre**.
