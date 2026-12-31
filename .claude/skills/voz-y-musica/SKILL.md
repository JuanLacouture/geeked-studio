---
name: voz-y-musica
description: Genera y ajusta la voz del narrador, las voces de personajes y la música del video. Úsala para cambiar de voz, acento, velocidad o idioma, usar ElevenLabs, poner una canción propia, o arreglar mezcla y volumen.
---

# Voz y música

Detalles: `docs/VOZ.md` y `docs/MUSICA.md`.

## Voz

- Por defecto, Kokoro en local: gratis, sin clave, narrador británico `bm_george`.
- Para una voz que **actúa**, Chatterbox con `"parts": 5`: el narrador dice cada quinta parte del video
  de un tirón y la emoción no salta de una frase a otra. Instalación y voces en `docs/VOZ.md`.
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
- `"music"` en un plano: `low` (bajo la voz), `up` (al frente) o `stop` (silencio). Los planos `hype`
  suben solos. Con `"drop"` en la configuración, cada subida cae en el estribillo.
- No descargues canciones de YouTube ni de otras webs: la persona aporta su copia.

## Sin efectos de sonido

Solo voz y música: nada de campanas, golpes ni "whoosh". El remate se marca callando la música
(`"music": "stop"`).

Termina siempre con la skill `oidos`.
