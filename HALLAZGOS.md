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