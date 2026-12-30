---
name: voz-y-musica
description: Genera y ajusta la voz del narrador, las voces de personajes, la música y los efectos de sonido del video. Úsala para cambiar de voz, acento, velocidad o idioma, usar ElevenLabs, poner una canción propia, o arreglar mezcla y volumen.
---

# Voz y música

Detalles: `docs/VOZ.md` y `docs/MUSICA.md`.

## Voz

- Por defecto, Kokoro en local: gratis, sin clave, narrador británico `bm_george`.
- Más expresiva: ElevenLabs, con la variable `ELEVENLABS_API_KEY`. La clave la pone la persona;
  no la pidas en el chat ni la guardes en el repositorio.
- Se configura en `voice` (global), `cast.<id>.voice` (personaje) o `beats[].voice` (una frase).
- La puntuación dirige la actuación: punto para sequedad, coma para respirar.
- No clones la voz de una persona real sin su permiso. Para "sonar como esos videos" basta un
  narrador británico serio a 180 palabras por minuto.

## Música

- Sin configurar nada suena una base original a 123,5 BPM, libre de derechos, que cambia sola a
  versión completa en los planos `hype`.
- Canción propia: ponla en `assets/music/` y usa `"music": {"file": "assets/music/x.mp3", "bpm": 123.5}`.
- Para usar el sonido viral, publica **sin música** (`"music": {"off": true}`) y añádelo en TikTok.
- `"music": "stop"` en un plano la corta en seco.

## Efectos

`ding`, `whoosh`, `boom`, `pop`, `click`, `scratch`, `crowd`, `sob`.
En el plano: `"sfx": ["ding", {"name": "boom", "at": 0.2}]`. Uno por golpe; no en todos los planos.

Termina siempre con la skill `oidos`.
