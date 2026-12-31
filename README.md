# Geeked Studio

**Estudio de código abierto para crear videos 3D verticales de comedia absurda con Claude y Blender.**
Tú das una idea; Claude escribe el guion, dirige los planos, anima los personajes, genera la voz,
los subtítulos y la música, y entrega un MP4 listo para TikTok, Reels o Shorts.

[![Demo: You're so geeked in a lift](docs/media/portada.jpg)](docs/media/demo.mp4)

▶ [Ver el video de demostración](docs/media/demo.mp4) · [English](#english)

## Empezar en 3 pasos

Necesitas [Claude Code](https://claude.com/claude-code) (terminal o app de escritorio) y
[Blender 5 o superior](https://www.blender.org/download/), que es gratis.

**1.** Abre Claude Code en una carpeta vacía y pega esto:

```text
Clona https://github.com/JuanLacouture/geeked-studio en esta carpeta, lee su CLAUDE.md
e instala lo que haga falta. Avísame cuando esté listo.
```

**2.** Cuando termine, abre Claude Code **dentro de la carpeta del proyecto**, para que cargue las
skills y los agentes.

**3.** Pide un video:

```text
/crear-video Alguien está tan geeked en el gimnasio que le pide permiso a la cinta de correr
```

<details>
<summary><b>Instalación manual</b></summary>

```powershell
git clone https://github.com/JuanLacouture/geeked-studio
cd geeked-studio
powershell -ExecutionPolicy Bypass -File setup.ps1
.venv\Scripts\python.exe studio\studio.py build demo-ascensor --draft
```

En macOS o Linux: `bash setup.sh` y `.venv/bin/python studio/studio.py …`. El desarrollo y las
pruebas se hicieron en Windows 11; en los otros sistemas está sin probar.

Si Blender no está en su carpeta habitual, crea `studio.local.json`:

```json
{"blender": "D:/Blender/blender.exe"}
```

</details>

## Qué incluye

| Skill | Para qué |
|---|---|
| `/crear-video` | Todo el proceso, de la idea al MP4 |
| `/guion-geeked` | Guiones con giros constantes y final en bucle |
| `/storyboard` | Planos, cámara, expresiones, ojos rojos, luces |
| `/artista-blender` | Personajes, escenarios y objetos nuevos |
| `/imagenes-ia` | Referencias visuales con Gemini o ChatGPT desde tu navegador |
| `/voz-y-musica` | Narrador, voces y música |
| `/oidos` | Claude "escucha": volumen, silencios, tono y espectrograma |
| `/analizar-referencia` | Ingeniería inversa del estilo de otro video |

**Agentes**: `guionista`, `director`, `artista-3d`, `productor-audio` y `critico`.

**Motor**: personajes con 11 expresiones, 16 poses y ojos que se enrojecen en cámara; 10 escenarios;
6 estados de luz; voz local gratuita; subtítulos sincronizados palabra a palabra; música original.

## Cómo funciona

```text
idea → guion → storyboard.json → voz con tiempos → Blender → subtítulos y mezcla → MP4
```

Un solo archivo de texto dirige el video:

```json
{
  "say": "You're so *geeked* in a lift | that when it says going up, | you say _congratulations._",
  "shots": [
    {"set": "lift", "mood": "cold", "actors": [{"id": "ziggy", "red": [0.1, 1]}], "cam": {"type": "close", "on": "ziggy", "push": 0.26}},
    {"cam": {"type": "insert", "at": [0, 0.9, 2.75]}},
    {"actors": [{"id": "ziggy", "face": ["geeked", "happy"]}], "cam": {"type": "medium", "on": "ziggy"}}
  ]
}
```

`|` corta el plano, `*rojo*` y `_amarillo_` colorean el subtítulo. Los cortes caen solos en la palabra.

| Comando (`python studio/studio.py …`) | Qué hace |
|---|---|
| `doctor` | Revisa la instalación |
| `new <nombre>` | Crea un proyecto |
| `check <nombre>` | Valida el storyboard |
| `voice <nombre>` | Voz, música y duración real |
| `preview <nombre>` | Un fotograma por plano |
| `audit <nombre>` | Detecta cuerpos que atraviesan paredes, objetos o personas |
| `build <nombre> --part 2/5` | Renderiza solo una parte; un `build` final las une |
| `build <nombre> [--draft]` | Video completo; solo renderiza lo que cambió |
| `blend <nombre> <plano>` | Guarda un plano como `.blend` editable |
| `ears <archivo>` | Informe de audio |

**Tiempo de render**: en un portátil con RTX 3050 (4 GB), entre 0,3 y 0,4 s por fotograma. Un video de
55 s tarda unos 10 minutos. Con `--percent 100` sale a 1080p nativo.

## Documentación

- [Biblia de estilo](docs/ESTILO.md): cortes, cámara, ojos, luces. Con medidas de videos reales
- [Cómo se escriben los guiones](docs/GUION.md)
- [Formato del storyboard](docs/STORYBOARD.md)
- [Voz](docs/VOZ.md) · [Música](docs/MUSICA.md) · [Skills de Blender](docs/SKILLS-BLENDER.md)

## Música y derechos

La canción de la tendencia es "Voyage Voyage – Electro Edit" (Desireless, DJ Allan Back, DJ WS).
Tiene derechos de autor y **no se incluye**: [así se usa correctamente](docs/MUSICA.md). El repositorio
trae una base original libre. El estilo se estudió de videos públicos, pero guion, personajes y
código son propios; no hay relación con sus creadores.

Código con licencia [MIT](LICENSE). Tipografía Poppins con licencia [OFL](assets/fonts/OFL.txt).

---

## English

**Open-source studio to make absurd-comedy 3D vertical videos with Claude and Blender.** You give an
idea; Claude writes the script, directs the shots, animates the characters in Blender and adds a
British deadpan voice, word-synced captions and music.

**Quick start.** Install [Blender 5+](https://www.blender.org/download/), open
[Claude Code](https://claude.com/claude-code) in an empty folder and paste:

```text
Clone https://github.com/JuanLacouture/geeked-studio here, read its CLAUDE.md and install
whatever is missing. Talk to me in English.
```

Then open Claude Code inside the project folder and ask:
`/crear-video someone so geeked at the gym that he asks the treadmill for permission`.

Docs and skills are written in Spanish; Claude reads them and answers in your language. Built and
tested on Windows 11; macOS and Linux (`bash setup.sh`) are untested. MIT licence. The trend's song
is copyrighted and not included; an original royalty-free loop is.
