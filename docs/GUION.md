# Cómo se escriben estos guiones

Extraído de comparar la estructura de 6 guiones virales del formato. Aquí hay mecánicas,
no textos ajenos: escribe siempre historias nuevas.

## La regla que sostiene todo

> **El mundo es absurdo, pero todos se comportan con lógica.**

Nadie dice "qué locura". Alguien hace algo imposible, el protagonista lo evalúa y responde
"fair enough". La risa sale del **tono serio**, no del disparate. Si un personaje se
sorprende de más, el chiste se muere.

## La lógica del que va "high"

El guion no es una lista de cosas raras. Es **un solo malentendido, muy humano, llevado hasta el
final con toda la lógica del mundo**.

1. **Empieza por algo que le ha pasado a todos.** Responder "igualmente" al camarero, saludar a
   quien no te saludaba, reírte sin haber oído el chiste.
2. **Aplica una sola conclusión equivocada.** "Le he dicho *igualmente*, así que lo he invitado."
3. **A partir de ahí, todo es consecuencia.** Entre escena y escena tiene que caber un "**por eso**"
   o un "**pero**". Si lo único que cabe es "y luego", la escena sobra.
4. **El protagonista siempre tiene una razón** para lo que hace, y suele ser la buena educación,
   la vergüenza o el hambre.
5. **El final vuelve a la frase del principio** con otro significado.

Prueba: cuenta la historia en una frase. "Dice *igualmente* y acaba con once personas cenando en
casa" funciona. "Sube a un ascensor, va a una cocina y luego hay una fiesta" no: son cosas sueltas.

## El gancho (0–4 s)

`You're so geeked at [lugar cotidiano] that [consecuencia absurda pero concreta].`

- El lugar se entiende en una palabra.
- La consecuencia ya es un chiste completo: tiene que funcionar sola.
- Nunca se explica por qué está así.

## Las pausas de la música

En el video del funeral hay tres huecos sin voz de unos 3 s (medidos en sus subtítulos: segundos
35, 92 y 117). La música pasa al frente, todos bailan o corren, y vuelve la historia. Pon **2 o 3
por video**, siempre justo después de un giro: son el premio. En el storyboard: `"hold": 2.6` con
`"mood": "hype"`. La salida es seca: alguien corta la música.

## Tres motores de historia

Elige **uno** por video.

### A. Escalada
Cada escena acepta la anterior y sube un escalón. Un funeral acaba en carrera y vuelve al
funeral. Pide varios ambientes. 90–170 s.

### B. Malentendido
El protagonista lee mal una situación obvia y el público va por delante de él. Se plantan
3 o 4 pistas que él explica mal, hasta que alguien dice la verdad en una frase corta.
La revelación **reinterpreta todo lo anterior**. 60–95 s.

### C. Obsesión con una nimiedad
Un problema ridículo (un ruido, 37 centavos) tratado como un caso policial. Cada vez se
involucra alguien con más autoridad, y el último giro es íntimo, en voz baja. 45–75 s.

## Estructura por tiempo (video de 60 s)

| Tiempo | Qué pasa |
|---|---|
| 0–4 s | Gancho |
| 4–12 s | Primera reacción seria. Alguien le sigue el juego |
| 12–25 s | Primer giro: el objeto o la persona hace algo imposible |
| 25–40 s | Escalada. Entra la autoridad. Momento hype |
| 40–50 s | Corte seco: silencio, todos lo miran |
| 50–57 s | Giro grande que reinterpreta lo anterior |
| 57–60 s | Remate pequeño o bucle al gancho |

**Un giro cada 8–10 segundos.** Si pasan 10 s sin algo inesperado, corta.

## Herramientas de comedia

| Herramienta | Cómo funciona |
|---|---|
| **Aceptación seca** | Algo imposible → "Fair enough." |
| **Espejo** | "You look at him. He looks at you." Alarga la tensión y da dos planos |
| **Detalle exacto** | 37 centavos, 5:47 PM, 1,2 metros. Lo concreto es más gracioso que "mucho" |
| **Autoridad cómplice** | Quien debía parar la locura la empeora |
| **Prioridad equivocada** | Ante lo imposible, le preocupa una tontería |
| **Bajón** | Tensión enorme → queja doméstica minúscula |
| **Regla de tres rota** | Dos normales, la tercera imposible: "Four. Five. Thursday." |
| **Semilla y cosecha** | Un detalle del segundo 10 vuelve en el 50 con otro sentido |
| **Personaje que vuelve** | El raro del fondo reaparece en el peor momento |
| **Corte de rollo** | Euforia → alguien apaga la música → silencio |
| **Bucle** | El final obliga a volver a ver el principio |

## Cómo suena

- Segunda persona, presente: "You look at the buttons."
- Frases de 3 a 9 palabras. Muchas de una: "Wait." "Nothing." "Don't."
- Conectores: *suddenly*, *slowly*, *fair enough*, *hang on*, *you look closer*.
- Británico coloquial: *bloke*, *mate*, *nan*, *quid*.
- Diálogo sin acotación si la imagen ya dice quién habla.
- 165–185 palabras por minuto: **unas 2,9 palabras por segundo**.
- **Palabrotas: sí, por defecto** (`"language": "spicy"`). Es parte del formato: *fucking geeked*,
  *fuck*, *what the fuck*, *holy shit*. Van como refuerzo de ritmo, una cada 6–8 s, la primera en el
  gancho. Dirigidas a la situación; nunca insultos contra un grupo de personas. Con `"clean"` se
  quitan si la persona lo pide.

## Proceso para el guionista

1. Escribe **10 ganchos** en 10 lugares distintos. Descarta los que necesiten explicación.
2. Elige motor (A, B o C) y escribe **primero el giro final**.
3. Planta dos semillas para ese final en el primer tercio.
4. Escribe todo en frases cortas. Marca los cortes con `|`.
5. Léelo en voz alta. Quita toda frase que no sea acción, reacción o giro.
6. Pasa la lista de control.

## Lista de control

- [ ] ¿Se resume en una frase con causa y efecto?
- [ ] ¿Entre cada escena cabe un "por eso" o un "pero"?
- [ ] ¿El malentendido inicial le ha pasado a cualquiera?
- [ ] ¿Hay 2 o 3 pausas donde manda la música?
- [ ] ¿El gancho hace gracia sin contexto?
- [ ] ¿Hay un giro cada 8–10 s?
- [ ] ¿Alguien explica el chiste? Bórralo.
- [ ] ¿Hay al menos una "aceptación seca"?
- [ ] ¿El giro final cambia el sentido de algo anterior?
- [ ] ¿Vuelve algo del principio?
- [ ] ¿Cada frase se puede **ver** en un plano?
- [ ] ¿Hay al menos un salto a hype y un corte de rollo?
- [ ] ¿Se burla de la situación y no de un grupo de personas?
- [ ] ¿Es una historia nuestra, no una versión de otra ya publicada?
