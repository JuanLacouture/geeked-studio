# Voz

## Qué usan los videos originales

Narrador masculino, muy serio, con guion británico. El acento **varía**: en un video de Flipwick medido
el 30 de diciembre de 2026 la voz es estadounidense (pronuncia la "r" de *floor*), va a 192 palabras por
minuto y su tono recorre 18 semitonos; Kokoro recorre unos 8 y por eso suena plano. Uno de los creadores del formato acredita
ElevenLabs, pero **ninguno publica el nombre de la voz**, así que no podemos afirmar cuál es.
Lo que se replica es el carácter: acento, sequedad y velocidad.

## Kokoro (por defecto)

Gratis, local, licencia Apache 2.0. Da tiempos por palabra, con los que se sincronizan
subtítulos y cortes.

| Voz | Uso |
|---|---|
| `bm_george` | Narrador (por defecto) |
| `bm_fable`, `bm_lewis`, `bm_daniel` | Otros británicos |
| `bf_emma`, `bf_isabella` | Británicas |
| `am_michael`, `af_heart` | Estadounidenses |
| `em_alex`, `ef_dora` | Español (sin tiempos por palabra: se estiman) |

Es correcta, pero **menos expresiva** que la de los originales. Trucos: frases cortas, signos de
exclamación solo en los gritos y `speed` entre 1,2 y 1,3.

### Más voces con las mismas voces

`"pitch"` cambia el tono sin cambiar la duración: `{"voice": "bm_daniel", "speed": 1.0, "pitch": 0.84}` es
un señor mayor y grave; `1.12`, alguien pequeño. Entre 0,8 y 1,2 suena natural.

## Chatterbox (recomendado si hay GPU)

Gratis, local, licencia MIT. **Actúa**: sube, baja y exagera. Necesita unos 3 GB de memoria gráfica
y una instalación aparte (unos 7 GB con los modelos):

```powershell
uv venv --python 3.11 .cache/venv-cb
```

```powershell
uv pip install --python .cache/venv-cb/Scripts/python.exe chatterbox-tts "setuptools<81"
```

```powershell
uv pip install --python .cache/venv-cb/Scripts/python.exe --reinstall-package torch --reinstall-package torchaudio "torch==2.6.0+cu124" "torchaudio==2.6.0+cu124" --index-url https://download.pytorch.org/whl/cu124
```

```json
"voice": {"engine": "chatterbox", "voice": "robert", "speed": 1.0, "exaggeration": 0.85, "cfg": 0.35, "takes": 5, "parts": 5}
```

- `voice`: una muestra de `assets/voices/` ([origen y licencias](../assets/voices/LICENCIAS.md)). `robert` es el narrador.
- `parts`: divide el video en partes y dice cada una **de un tirón**, así la emoción es continua. La primera
  toma larga fija tono, expresividad y ritmo; las demás se eligen por parecerse a ella.
- `takes`: intentos por parte. Se queda el que mejor dice el texto.
- `silence`: pausa máxima entre palabras (0,3 s).
- Con la gráfica ocupada en un render, `STUDIO_VOICE=cpu` usa el procesador (más lento).

## ElevenLabs (opcional, de pago)

Más actuada. En la [biblioteca de voces](https://elevenlabs.io/voice-library) filtra por
*British*, *male*, *deadpan* o *narration*, copia el identificador y:

```powershell
$env:ELEVENLABS_API_KEY = "tu-clave"
```

```json
"voice": {"engine": "elevenlabs", "voice": "ID_DE_LA_VOZ", "speed": 1.1, "stability": 0.35, "style": 0.5}
```

La integración está escrita según su API pública, pero no se ha probado con una clave real.
La clave nunca va en un archivo del repositorio.

## Clonar voces

Solo la tuya o con permiso expreso de la persona.
