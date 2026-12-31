# Estudio de videos 3D "geeked"

Crea videos verticales de comedia absurda: guion, voz, personajes 3D en Blender, subtítulos y música.
Responde en el idioma de la persona.

## Al abrir el proyecto por primera vez

1. Ejecuta el diagnóstico: `.venv/Scripts/python.exe studio/studio.py doctor`
   (macOS y Linux: `.venv/bin/python studio/studio.py doctor`).
2. Si no existe `.venv` o falta algo, explica qué instala `setup.ps1` / `setup.sh` (FFmpeg, Python
   3.12 y la voz Kokoro, unos 2,5 GB) y ejecútalo cuando la persona acepte. Blender 5 o superior se
   instala aparte.
3. Con todo bien, ofrece hacer un video con la skill `crear-video`.

## Mapa

- `docs/ESTILO.md`: biblia visual con medidas. `docs/GUION.md`: cómo se escribe. Son la referencia.
- `docs/STORYBOARD.md`: formato del archivo que dirige cada video.
- `.claude/skills/`: crear-video (principal), guion-geeked, storyboard, artista-blender, imagenes-ia,
  voz-y-musica, oidos, analizar-referencia.
- `.claude/agents/`: guionista, director, artista-3d, productor-audio, critico.
- `studio/`: motor. `projects/<nombre>/storyboard.json`: un video. `projects/demo-ascensor`: ejemplo.

## Reglas

- **Mira** siempre los fotogramas antes de decir que un video está bien.
- Todo cambio en `studio/blender/*.py` obliga a renderizar de nuevo todos los planos. Para algo de un
  solo video usa `projects/<nombre>/custom.py`.
- Con 4–6 GB de memoria gráfica usa un solo proceso (`--workers 1`, por defecto): con más va más lento.
- **Sin efectos de sonido**: solo voz y música.
- Voz y render usan la misma gráfica: nunca a la vez. En videos largos, por partes: `"parts": 5` en la
  voz y `build <nombre> --part 1/5` … `5/5`; un `build` final los une.
- `custom.py` es código que se ejecuta: no abras proyectos de desconocidos sin leerlo antes.
- Guiones, personajes y música propios. No subas al repositorio canciones con derechos ni claves.
- No publiques en redes sin que lo pidan.
