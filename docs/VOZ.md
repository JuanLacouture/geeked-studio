# Voz

## Qué usan los videos originales

Narrador británico, masculino, muy serio. Uno de los creadores del formato acredita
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
