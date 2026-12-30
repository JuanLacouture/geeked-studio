# Música

## La canción de la tendencia

**"Voyage Voyage – Electro Edit"** · Desireless, DJ Allan Back y DJ WS · 20 de noviembre de 2026

- [Spotify](https://open.spotify.com/track/6e8DPt4moZCcdqLrOGsFKB)
- [Enlace oficial a plataformas](https://desirelesses.lnk.to/voyage-voyage-electro-edit-ft-dj-allan-back-dj-ws/youtubemusic)

Aparece etiquetada como sonido oficial en videos de la tendencia. Medimos unos 123,5 BPM.

Tiene derechos de autor, así que **no viene en este repositorio** ni la descarga ningún script.

## Cómo usarla bien

**Opción recomendada: añadirla dentro de TikTok.**

1. Genera el video sin música: `"music": {"off": true, "bpm": 123.5}`.
2. Súbelo, toca *Añadir sonido*, busca "Voyage Voyage Electro Edit".
3. Baja el volumen del sonido añadido a un 10–20 % y deja el original al 100 %.

El video queda asociado al sonido, que es parte de lo que mueve la tendencia. Las cuentas de
empresa suelen tener un catálogo distinto: comprueba que te aparezca.

**Opción 2: tu copia comprada.** Ponla en `assets/music/` (Git la ignora) y configura:

```json
"music": {"file": "assets/music/voyage.mp3", "bpm": 123.5, "start": 0, "gain_db": 0}
```

Tener la copia no da permiso para publicarla: TikTok, YouTube o Instagram pueden silenciar el video.

## La base incluida

Sin configurar nada suena una base synth-pop original, generada por código al mismo tempo. No
copia la melodía de la canción y se puede usar libremente. Sube sola en los planos `hype`.
