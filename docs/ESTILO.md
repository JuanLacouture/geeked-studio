# Biblia de estilo: videos 3D "you're so geeked…"

Resultado de la ingeniería inversa de 6 videos de 5 creadores (diciembre de 2026).
Los números marcados con 📏 se midieron sobre los fotogramas; el resto es observación.

| Video de referencia | Duración | Vistas | Voz |
|---|---|---|---|
| History After Dark, funeral | 171 s | 1,5 M | Narrador británico |
| History After Dark, pub | 148 s | 708 K | Narrador británico |
| nali.az, boda | 93 s | 981 K | Narrador |
| Fried Dez, propina de 37 centavos | 50 s | 191 K | Diálogo entre personajes |
| scene.lol, examen | 73 s | 140 K | Narrador |
| Flipwick, piscina | 128 s | 133 K | Narrador británico |

## 1. Ritmo de cortes 📏

| Video | Mediana entre cortes | 10 % más corto | 10 % más largo |
|---|---|---|---|
| Funeral (primeros 48 s) | 1,0 s | 0,6 s | 2,2 s |
| Examen (primeros 45 s) | 1,2 s | 0,5 s | 2,1 s |
| Boda (primeros 45 s) | 1,7 s | 0,9 s | 2,9 s |

- **Nunca un plano de más de 3 s.** Una frase larga lleva 2 o 3 planos.
- El corte cae unos 0,1 s **antes** de que cambie el subtítulo.
- La cadena básica es **causa → reacción**: inserto de lo que pasa (la silla, la mano, el
  cartel) y corte a la cara que lo procesa.
- El chiste más seco va en el plano más quieto. Silencio de 0,3 a 0,6 s después.

## 2. Cámara 📏

- Se mueve **en todos los planos**, siempre suave (acelera y frena, nunca lineal).
- Empuje fuerte en caras: la cabeza crece cerca de un 35 % en un segundo.
- Deriva lateral lenta en planos de grupo; se asienta hacia el final.
- Altura de los ojos del personaje o más baja. Lente algo angular. Fondo desenfocado.
- Repertorio: `wide`, `medium`, `close`, `xclose` (ojos), `insert` (objeto), `pov`
  (manos o pantalla), `top` (cenital), `low`, `two` (dos personajes), `over` (sobre el hombro).
- No repetir el mismo encuadre dos veces seguidas.

## 3. Animación de personajes

- **Fotograma completo** (30 fps): todos los fotogramas cambian 📏. No es stop-motion.
- Poses claras: se llega a la pose en 0,3–0,4 s con ease-in-out y se **sostiene**.
  Entre poses solo hay respiración, micro-balanceo y parpadeo.
- Parpadeo de 2–3 fotogramas cada 2–4 s; muchas veces justo al empezar el plano.
- **Una acción por plano.** Si hay que explicar qué está pasando, el plano está mal.
- Nada arranca ni frena de golpe: curva suave, un pelín de rebote al llegar y las partes en
  cadena (ojos, cabeza, hombro, antebrazo). El motor ya lo hace solo.
- Los pasos siguen la distancia recorrida: los pies no patinan.
- **Nadie atraviesa nada** salvo que el guion lo diga. `studio audit` lo comprueba con la geometría.
- La cabeza hace el trabajo: ladearla, girarla despacio, asentir. El cuerpo casi no actúa.
- La mirada llega antes que la cabeza (unos 0,1 s).
- Al hablar, la boca se abre con el volumen de la voz. Al callar, línea fina.
- Impacto: líneas blancas y amarillas que salen del objeto durante 0,3 s, más temblor de cámara.

**Nada se queda quieto.** Mientras alguien está en pantalla se mueven a la vez el peso del cuerpo, los
hombros, los brazos, la cabeza, las cejas, los párpados y los ojos, con ritmos distintos para que no
parezca un bucle. Lo hace solo la clase `Life` de `studio/blender/characters.py`; los pies siguen
plantados. Los objetos protagonistas llevan `sway`. La quietud también es un recurso: baja `life` a 0,6
en el personaje que debe dar mal rollo.

## 4. Personajes

Proporción de juguete: la cabeza es casi la mitad de la altura. Todo son esferas y cápsulas,
acabado mate, sin contornos.

**Ojos (lo más importante)**
- Óvalos planos y enormes, muy separados, pegados a la cara.
- Iris marrón ovalado, pupila casi negra, brillo en "flor" de 5 puntitos más un punto suelto abajo.
- Párpado del color de la piel con **corte recto horizontal**. Es lo que da la cara de "geeked".
- Cejas gruesas, separadas de la cabeza. Con solo girarlas cambia toda la expresión.

**Ojos rojos**
- No es un color plano: el centro queda rosa pálido y el borde rojo-rosado.
- Solo los lleva el protagonista (o quien esté en su misma onda). Los demás tienen el ojo
  blanco: ese contraste cuenta quién está "ido" sin explicarlo.
- Se pueden **enrojecer en cámara** animando `red` de 0 a 1.
- Estado normal: párpado al 30–40 %. Susto: ojo completamente abierto, pero **sigue rojo**.

| Expresión | Párpado | Cejas | Boca | Uso |
|---|---|---|---|---|
| `geeked` | medio | planas | media sonrisa | estado base |
| `focus` | medio | bajas | recta | "wait…" |
| `shock` | abierto | altas | abierta | giro |
| `suspicious` | medio, mira de lado | una alta | recta | duda |
| `hype` | abierto | altas | sonrisa abierta | euforia |
| `closed` | cerrado | planas | sonrisa | paz, disfrute |
| `angry` | bajo | en V | recta | autoridad |

**Vestuario**: un color plano y saturado por personaje, reconocible en miniatura.
El protagonista nunca cambia de ropa: hace falta para el final en bucle ("sudadera verde,
ojos rojos… eres tú").

**Reparto típico**: protagonista, colega, autoridad (cura, profe, casero), señora mayor,
y un desconocido que hace algo raro al fondo y vuelve más tarde.

## 5. Ambientes

- Lugar **cotidiano y reconocible en un fotograma**: iglesia, pub, aula, piscina, sofá.
- Los videos largos cambian de sitio (el funeral recorre iglesia, calle, coche fúnebre,
  carretera, circuito y podio) y **siempre vuelven al primero**.
- Cada cambio de lugar es un escalón de absurdo, no un adorno.
- El fondo se repite con pocos elementos grandes: estantería, vidriera, pizarra, gradas.
- Figurantes desenfocados mirando a cámara: dan escala y juzgan.

## 6. Luz: dos estados 📏

| Estado | Cómo es | Cuándo |
|---|---|---|
| **Normal** | Cálida, naranja al frente, sombras moradas o azuladas | 80 % del video |
| **Hype** | Pantalla partida: azul a la izquierda, rojo-magenta a la derecha, haces de colores, lámparas de color | Drop, celebración, aceleración |

El salto de normal a hype es **instantáneo**, en el golpe de la música, y vuelve de golpe a
normal cuando alguien corta el rollo. Ese apagón es un chiste por sí solo.
Variantes: `day`, `night`, `cold` (oficina, ascensor), `sad`.

## 7. Subtítulos

- Sans geométrica muy gruesa (Poppins Bold), con borde negro grueso y sin caja.
- De 1 a 4 palabras. Cambian en seco, **sin animación**.
- Centrados, a dos tercios de altura: por debajo de la cara y por encima de la interfaz.
- Blanco = normal. **Amarillo** = hype o dato importante. **Rojo** = palabrota o palabra clave.
- MAYÚSCULAS solo para gritos o énfasis.
- Textos de pantalla opcionales arriba (velocidad, hora, "POV: …") en amarillo.

## 8. Voz

- Hombre, inglés británico coloquial, **serio**. Cuenta un disparate como si fuera normal.
- Entre 165 y 185 palabras por minuto, casi sin aire entre frases.
- Muy modulada 📏 (tono entre unos 105 y 260 Hz, medido con música de fondo).
- El mismo narrador hace las voces de los personajes.

## 9. Música

- **"Voyage Voyage – Electro Edit"**, de Desireless, DJ Allan Back y DJ WS (20 nov 2026).
  Es el sonido etiquetado por TikTok en los videos de nali.az y Fried Dez.
- Alrededor de 123,5 BPM 📏.
- Suena de principio a fin, baja bajo la voz, y **pasa al frente 2 o 3 veces por video**, unos 3 s
  sin narración, antes de volver a bajar.
- Está protegida por derechos de autor: ver [MUSICA.md](MUSICA.md).

## 10. Nuestro toque

Lo que mejoramos sin perder el formato:

1. **Protagonista propio** (Ziggy: gorro morado, rizos, sudadera verde azulada), no una copia.
2. **Ojos con intención**: el enrojecimiento se anima en momentos concretos.
3. **Luz que cuenta el chiste**: el estado de luz va escrito en el guion, plano a plano.
4. **Pistas visuales** plantadas al fondo que solo se entienden en la segunda vuelta.
5. **Bucle real**: el último plano repite encuadre y frase del primero.
