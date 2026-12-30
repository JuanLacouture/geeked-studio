---
name: analizar-referencia
description: Ingeniería inversa de un video de referencia (TikTok, Reels, Shorts) para sacar ritmo de cortes, cámara, animación, luz, subtítulos y estructura del guion, para aplicar el estilo a videos propios. Úsala cuando compartan un enlace y digan "quiero que se vea así" o pidan estudiar una cuenta o tendencia.
---

# Analizar una referencia

Se extrae el **método**, no el contenido: ni guion, ni personajes, ni audio ajenos.

## Con el navegador (sin descargar)

1. Abre el video, espera 5 s y pausa.
2. **Hoja de contacto**: con JavaScript, recorre el video con `currentTime`, dibuja cada fotograma
   en un `<canvas>` dentro de una rejilla a pantalla completa y haz una captura. 16 fotogramas
   por captura (2 filas de 8).
3. Haz tres pasadas:
   - todo el video, para ambientes, luces y reparto;
   - 16 fotogramas en 1,5 s, para ver cómo se mueven cámara y cara;
   - recorte de la cara, para ojos y expresiones.
4. **Cortes**: compara el histograma de color cada 0,15–0,2 s. Un salto es un corte. Anota
   mediana, 10 % más corto y 10 % más largo.
5. **Guion**: si hay subtítulos automáticos, léelos para sacar la estructura: gancho, segundos entre
   giros, qué vuelve al final. No guardes el texto.
6. **Sonido**: mira el nombre del audio etiquetado. Varios videos de la misma tendencia lo confirman.

## Informe

Duración · mediana de plano · tipos de plano · movimiento de cámara · estados de luz · paleta ·
expresiones · subtítulos (tipografía, palabras, colores) · voz · música · estructura del guion ·
**qué copiar del método y qué hacer distinto**.

Actualiza `docs/ESTILO.md` solo si aparece algo nuevo y medido. Compara al menos 3 videos antes de
dar algo por regla.
