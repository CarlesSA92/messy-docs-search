1. Las preguntas con otras palabras: BM25 falla y la híbrida lo empeora. En "¿Cuánto tiempo tiene un comprador para arrepentirse y devolver algo?":

BM25 falla. No tiene lematización: "devolver" y "devolución" son palabras distintas para él. Se agarra a "tiempo", que aparece en "entregas a tiempo" (sla-delivery#1).
La densa acierta a la primera con returns-policy#1.
La híbrida baja el acierto al 4º puesto. RRF premia que los dos métodos coincidan, y sla-delivery#1 sale 1º en BM25 y 5º en la densa.

Hay además un detalle de mi código: BM25 mete en la fusión también los chunks con puntuación 0 (los 0.0000), en un orden arbitrario, y RRF les da puntos igualmente. Un chunk que no contiene ninguna palabra de la pregunta no debería sumar ese voto. No lo cambio todavía: en el paso 6 lo arreglaremos y mediremos el antes y el después. Una historia del tipo "encontré un fallo en la fusión y lo medí" vale mucho en la entrevista.

2. Los permisos funcionan, pero el umbral de 0,35 no separa bien. Con soporte no sale ninguna tarifa, y eso está bien. Pero fíjate en los cosenos:

0,389 en la respuesta correcta a la pregunta de SEUR.
0,393 en carrier-coverage#1 para la pregunta de Zaragoza, que no responde nada.

Lo irrelevante puntúa más que lo correcto, así que un umbral de coseno por sí solo no basta para decidir cuándo decir "no lo sé". El 0,35 venía de TrackFlow, con otro corpus. Lo recalibraremos en el paso 7, y por eso eval.py ya imprime el coseno de cada pregunta.

3. Dividir la tabla por filas funciona. En la pregunta de Zaragoza con comercial, los dos métodos ponen storage-rates#4 en primer lugar. Que en BM25 salga 2ª la fila de Los Ángeles a 18 USD tiene una explicación: esa fila repite "metro cúbico al mes" en la columna nota, y BM25 premia las palabras repetidas.


Qué dicen tus resultados

1. La densa gana en general, y la híbrida no la supera. MRR: densa 0,924, híbrida 0,920, BM25 0,864. Es lo contrario de lo que dice la teoría ("la híbrida es la opción por defecto"), y en la entrevista eso es bueno: demuestra que mediste en vez de repetir.

2. Pero hay que leer por tipo de pregunta:

Tipo	Gana	Preguntas que lo explican
exact	BM25 e híbrida (1,0) frente a densa (0,917)	q05 "SLA en Black Friday": la densa lo pone 2º, BM25 y la híbrida 1º. Un nombre literal
paraphrase	Densa (0,926) frente a BM25 (0,722)	q09: BM25 pone el acierto en el puesto 22 (de 28) y la densa en el 1º. q08: 11º frente a 1º
two_column	BM25 e híbrida	q20: la densa 2º, la híbrida 1º

O sea, cada método falla donde la teoría dice que fallará. La híbrida recupera los fallos de la densa (q05, q11, q20), pero estropea dos aciertos suyos: q08 (del 1º al 4º) y q09 (del 1º al 16º).

3. q09 es el fallo que te comenté en el paso 4. Un chunk que solo encuentra la densa suma un único voto: 1/61 = 0,0164. Cualquier chunk que esté en las dos listas suma como mínimo 1/80 + 1/80 = 0,025 y le gana. El problema es que la lista de BM25 incluía chunks con puntuación 0, en orden arbitrario. Esos chunks recibían un voto de BM25 sin contener ninguna palabra de la pregunta, y así unos 15 chunks irrelevantes adelantaban al correcto.

4. Ojo con el tamaño de la muestra. Con 22 preguntas, cada una vale 0,045 de Recall. La diferencia de 0,004 de MRR entre la densa y la híbrida es una sola pregunta: es ruido, no una conclusión. Decir esto en la entrevista suena a senior.

Gana BM25: q05. "Black Friday" es un nombre literal y la densa lo pone 2º.
Gana la densa: q09. "Compró en EE. UU. y lo devuelve en España": BM25 no encuentra nada en el top 20 y la densa acierta a la primera.
La búsqueda trae algo parecido, pero la respuesta correcta es "no lo sé": q24 (el paquete de 3 kg con UPS). Su coseno, 0,43, es más alto que el de q05 (0,364), q01 (0,389) o q20 (0,426), que sí tienen respuesta. Ningún umbral de coseno separa los dos grupos: si lo pones por debajo de 0,43, q24 pasa; si lo pones por encima, pierdes tres respuestas buenas. Por eso en el paso 7 el "no lo sé" no se decide solo con el coseno.

Qué método usar

Este es el razonamiento en los 5 pasos de la guía, tal como lo contarías en la entrevista:

Límite: las preguntas reales de un account manager usan sus propias palabras, y el corpus tiene pocos códigos o identificadores exactos.
Opciones: densa (MRR 0,924), híbrida (0,894), BM25 (0,818).
Elección: la densa para la respuesta final. Es la que mejor mide con mis datos, y la híbrida solo gana en dos preguntas (q05, q20) mientras pierde en tres (q08, q09, q11).
Riesgo: con códigos tipo "ERR-4012" o SKUs, la densa fallaría, y ahí BM25 es imprescindible. Además, son 22 preguntas: cada una mueve el MRR unos 0,04.
Prueba: si el corpus incorporara códigos, añadiría preguntas exact con códigos a la clave, volvería a medir y probablemente pasaría a la híbrida.

1. La métrica de BM25 estaba inflada por empates a 0. Cuando la pregunta no comparte palabras con ningún chunk, el orden era arbitrario y a veces acertaba por suerte (q11). Al quitar esos resultados, BM25 baja de 0,864 a 0,818 de MRR: es el número real.
2. RRF premia la coincidencia, no la fuerza. En q09, 15 chunks con palabras genéricas ("cliente", "España") suman dos votos y adelantan al chunk correcto, que solo encuentra la densa.
3. Con estos datos, la densa gana: MRR 0,924 frente a 0,894 de la híbrida. La híbrida solo ayuda en nombres literales (q05) y en el boletín (q20). La uso para la respuesta, y cambiaría a la híbrida si el corpus tuviera códigos.
4. Ningún umbral de coseno separa lo que tiene respuesta de lo que no: q24, sin respuesta, saca 0,43; q05, con respuesta, 0,364.

"Con más preguntas, el proveedor devolvió alguna respuesta vacía y mi código se rompía. Lo cambié para que una salida vacía cuente como 'no lo sé', nunca como un error ni como una respuesta inventada, y registro el finish_reason para saber por qué pasó"