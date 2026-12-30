---
name: imagenes-ia
description: Genera con Gemini o ChatGPT, desde el navegador de la persona, imágenes de concepto que sirven de guía para modelar sets y personajes en Blender, o fondos, carteles y pantallas para usar dentro de la escena. Úsala cuando haga falta una referencia visual, un fondo, un póster o una textura.
---

# Imágenes con Gemini y ChatGPT

- Gemini: https://gemini.google.com/app
- ChatGPT: https://chatgpt.com/

Necesita la extensión Claude in Chrome y que la persona ya haya iniciado sesión. No escribas
contraseñas, no cierres sesiones y no toques otros chats. Si no hay navegador, da el prompt para
que lo pegue la persona y guarde el resultado en `projects/<nombre>/images/`.

## Para qué

1. **Concepto (lo normal).** La imagen no sale en el video: se mira, se extraen colores, objetos
   y luz, y se reconstruye en 3D con `artista-blender`. Así la cámara se mueve de verdad.
2. **Pieza plana.** Póster, pantalla de móvil o cartel: prop `sign` o `phone` con `image`.
3. **Fondo.** Set `room` con `image`. Solo si la cámara casi no se mueve: es un plano sin volumen.

## Prompt base

> Vertical 9:16. Empty background set for a stylized 3D toy-like cartoon: **[LUGAR]**, seen
> straight on, camera at chest height. Chunky rounded shapes, smooth matte clay plastic, **[COLOR 1]**
> and **[COLOR 2]**, warm key light, purple soft shadows, saturated colours, shallow depth of field.
> Lower third is plain empty floor. No people, no characters, no text, no logos.

Para un personaje: "character sheet, front, side and back view, neutral pose, plain background,
big round head almost half of the height, no text".

## Pasos en el navegador

1. Abre la web en una pestaña nueva y espera a que cargue del todo antes de escribir.
2. Haz clic en el cuadro de texto y comprueba con una captura que tiene el foco.
3. Escribe el prompt en **una sola línea** (un salto de línea lo envía) y pulsa Enter.
4. Espera entre 20 y 60 s y haz una captura.
5. Descarga con el botón de la imagen y mueve el archivo a `projects/<nombre>/images/`.
6. Cierra la pestaña.

Elige uno solo por imagen. Si el primero no convence, prueba el otro con el mismo prompt.

No pidas personajes con derechos, marcas ni caras de personas reales.
