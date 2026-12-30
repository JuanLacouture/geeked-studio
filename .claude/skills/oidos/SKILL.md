---
name: oidos
description: Le da "oídos" a Claude. Analiza un audio o video y devuelve volumen, silencios, tono, tempo, saturación y una imagen con onda y espectrograma para revisarlo sin poder oírlo. Úsala para comprobar la mezcla, comparar una voz con una referencia o averiguar por qué algo suena mal.
---

# Oídos

`studio ears <archivo>` — acepta wav, mp3, mp4…

Después **mira** la imagen `*_ears.png` que genera.

| Dato | Bien | Si no |
|---|---|---|
| Loudness | -15 a -13 LUFS | revisa `gain_db` de la música |
| Peak | por debajo de -1 dBFS | baja efectos |
| Clipping | menos de 100 muestras | baja música o efectos |
| Silencios | solo tras un remate | reduce `pause` |
| Tempo | el de la canción (123,5) | corrige `bpm`: el baile va sincronizado |
| Tono (solo voz) | mediana de 100–170 Hz en narrador masculino | cambia de voz |

En el espectrograma: líneas verticales = golpes; bandas horizontales = música; bloques
ondulados entre 100 y 4000 Hz = voz. Si la música tapa esos bloques, baja `gain_db`.

Con `faster-whisper` instalado también transcribe, y sirve para detectar palabras mal dichas:
compara la transcripción con el guion.

Límite honesto: esto mide, no siente. Para el gusto (si la voz hace gracia), pide a la persona
que lo escuche.
