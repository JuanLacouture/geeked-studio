---
name: crear-video
description: Crea de principio a fin un video 3D vertical estilo "you're so geeked…" (guion absurdo, personajes de juguete en Blender, voz británica, subtítulos y música). Úsala cuando pidan un video nuevo, "hazme un video", una idea para TikTok o Reels en este estilo, o continuar uno a medias.
---

# Crear un video

Es la skill principal: coordina las demás. Antes de empezar lee `docs/ESTILO.md` y `docs/GUION.md`.

Comando base (Windows): `.venv/Scripts/python.exe studio/studio.py`.
En macOS y Linux: `.venv/bin/python studio/studio.py`. Abajo se abrevia como `studio`.

## Pasos

1. **Instalación.** `studio doctor`. Si falta algo, sigue la sección "Instalación" del README.
2. **Idea.** Si no dieron una, propón 3 ganchos de lugares distintos y deja elegir. Pregunta
   solo lo que cambie el resultado: idioma y duración. Las palabrotas van incluidas por defecto.
3. **Proyecto.** `studio new <nombre>`.
4. **Guion.** Skill `guion-geeked`. Enséñalo y espera el visto bueno: cambiar texto es gratis,
   cambiar renders no.
5. **Planos.** Skill `storyboard`: escribe `projects/<nombre>/storyboard.json`.
6. **Voz.** `studio voice <nombre>`. Objetivo: mediana de plano de 1,0 a 1,7 s, ninguno de más
   de 3,2 s, 165–185 palabras por minuto.
7. **Piezas que falten.** Skill `artista-blender` para personajes, sets u objetos nuevos.
8. **Vista previa.** `studio preview <nombre>` y **mira** `build/preview.jpg`. Corrige y repite
   hasta que se entienda la historia sin sonido. Después `studio audit <nombre>`: sin choques.
9. **Borrador.** `studio build <nombre> --draft`. Pásalo por la skill `oidos`.
10. **Final.** `studio build <nombre>` en segundo plano. Solo se renderiza lo que cambió.
11. **Revisión.** Agente `critico`. Entrega el MP4 con el texto y 3–5 hashtags sugeridos.

## Reglas

- No entregues sin haber mirado fotogramas del video final.
- Historia propia: no copies el guion ni el personaje de otra cuenta.
- Nunca subas el video a una red social sin que la persona lo pida.
- Música: ver `docs/MUSICA.md`.

## Agentes

Para videos de más de 60 s, o si piden varios a la vez, reparte: `guionista` → `director` →
`artista-3d` y `productor-audio` → `critico`. Para uno corto, hazlo tú con las skills.
