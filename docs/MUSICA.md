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

El video queda asociado al sonido, que es parte de lo que mueve la tendencia. Con este método el
volumen es fijo: para que suba y baje sola, usa la opción 2. Las cuentas de
empresa suelen tener un catálogo distinto: comprueba que te aparezca.

**Opción 2: tu copia comprada.** Ponla en `assets/music/` (Git la ignora) y configura:

```json
"music": {"file": "assets/music/voyage.mp3", "bpm": 123.5, "start": 0, "gain_db": 0}
```

Si solo hay una canción en la carpeta, se usa aunque no la nombres. Con `"drop": 45.2` (el segundo de
la canción donde entra el estribillo) cada momento `up` empieza justo ahí.

**Valores medidos para esta canción** (archivo de 3:12): el fragmento oficial de TikTok va del segundo
16,4 al 78; hay un corte en el 56,7 y vuelve con todo en el 58,7. Por eso:

```json
"music": {"file": "assets/music/tu-archivo.mp3", "bpm": 123.5, "start": 16.375, "drop": 58.69}
```

Tener la copia no da permiso para publicarla: TikTok, YouTube o Instagram pueden silenciar el video.

## La base incluida

Sin configurar nada suena una base synth-pop original, generada por código al mismo tempo. No
copia la melodía de la canción y se puede usar libremente. Sube sola en los planos `hype`.
