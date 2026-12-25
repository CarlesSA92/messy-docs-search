# messy-docs-search

Búsqueda híbrida (BM25 + embeddings + RRF) sobre documentos desordenados, con respuestas citadas, "no lo sé" cuando no hay evidencia y evaluación con Recall, MRR y Precision.

Proyecto de práctica para entrevistas de AI Engineering. El corpus sale de [TrackFlow](https://github.com/CarlesSA92/Trackflow-monorepo), una empresa de logística simulada de mi curso. **Es una demo: no lo usan personas reales.**

## Cómo ejecutarlo

```bash
uv sync
cp .env.example .env          # y pon tu LLM_API_KEY
uv run python ingest.py       # corpus/ → results/chunks.jsonl
uv run python search.py "¿Qué zonas cubre SEUR?" soporte
uv run python answer.py "¿Cuánto cuesta el metro cúbico al mes en Zaragoza?" comercial
uv run python eval.py         # métricas de búsqueda
uv run python answer.py --eval
uv run pytest -q              # 28 tests, sin llamadas a la API
```

## Cómo divido cada tipo de documento

| Tipo | Archivo | Regla | Por qué |
| --- | --- | --- | --- |
| Texto | 4 políticas `.md` | Un chunk por bloque; un bloque que termina en `:` va con el siguiente | No separar una regla de su excepción (SLA del 90 % y compensación del 5 %) |
| Tabla | `storage-rates.csv` | Un chunk por fila, repitiendo las cabeceras | "Zaragoza, 16" sin cabeceras no significa nada |
| Dos columnas | `boletin-semana-34.txt` | Cortar cada línea en el carácter 50, leer la columna izquierda y luego la derecha | Si no, cada chunk mezcla dos temas |

Los precios solo están en la tabla, no en el texto, para poder medir si dividir la tabla funciona.

Cada chunk lleva `chunk_id`, `source`, `doc_type`, `section`, `allowed_roles`, `version` (hash del contenido) y `updated_at`. Los permisos se aplican **antes** de ordenar y antes de construir el prompt: el modelo nunca recibe un chunk que el rol no puede ver.

## Resultados de búsqueda

26 preguntas escritas antes de programar la búsqueda: 22 con respuesta (exactas, con otras palabras, sobre la tabla y sobre el boletín), 3 sin respuesta y 1 de permisos. k = 5.

| Método | Recall@5 | MRR | Precision@5 |
| --- | --- | --- | --- |
| BM25 | 0,864 | 0,818 | 0,182 |
| Densa (embeddings) | **0,977** | **0,924** | 0,209 |
| Híbrida (RRF) | 0,955 | 0,894 | 0,200 |

| MRR por tipo | BM25 | Densa | Híbrida |
| --- | --- | --- | --- |
| Términos exactos | 1,0 | 0,917 | 1,0 |
| Otras palabras | 0,611 | 0,926 | 0,741 |
| Tabla | 0,875 | 1,0 | 1,0 |
| Dos columnas | 1,0 | 0,833 | 1,0 |

Chunks prohibidos devueltos: 0. Precision@5 es baja por construcción: casi todas las preguntas tienen un único chunk correcto, así que el máximo es 0,2.

**Uso la densa para responder.** La híbrida gana en nombres literales ("Black Friday") pero pierde en preguntas con otras palabras. Con códigos o SKUs en el corpus volvería a medir y probablemente cambiaría a la híbrida.

## Resultados de las respuestas

| | Resultado |
| --- | --- |
| Responde cuando hay respuesta | 22/22 |
| Cita un chunk esperado | 22/22 |
| Dice "no lo sé" cuando no hay respuesta | 4/4 |

El "no lo sé" pasa por tres filtros: un suelo de coseno de 0,30, que solo filtra lo claramente fuera de tema y ahorra la llamada al modelo; el modelo responde `NO_LO_SE` si los documentos no contienen la respuesta; y la respuesta se rechaza si no cita ningún chunk de los que recibió. Una respuesta vacía del proveedor también cuenta como "no lo sé".

## Lo que aprendí

- **Gana BM25:** "¿Qué pasa con el SLA en Black Friday?" La densa lo pone 2º.
- **Gana la densa:** "Compró en EE. UU. y lo devuelve en España". BM25 no lo encuentra en el top 20; la densa, 1º.
- **La búsqueda trae algo parecido, pero la respuesta es "no lo sé":** "¿Cuánto cuesta enviar 3 kg con UPS?" Recupera el chunk de UPS con coseno 0,43 (más alto que varias preguntas con respuesta), pero no hay ningún precio. Por eso el "no lo sé" no puede depender solo de un umbral de coseno.
- **Cuando cambia un archivo:** `uv run python ingest.py corpus/storage-rates.csv` borra todos los chunks de ese archivo y añade los nuevos, con nueva versión. La respuesta pasa de 16 a 17 EUR y no queda ningún chunk antiguo.
- **Mi primera métrica de BM25 estaba inflada:** con puntuación 0, el orden era arbitrario y a veces acertaba por suerte. Al quitar esos resultados bajó de 0,864 a 0,818 de MRR.
- **RRF premia que los métodos coincidan, no la fuerza de la coincidencia:** chunks con palabras genéricas ("cliente", "España") adelantan al correcto cuando solo lo encuentra la densa.

Más detalle en [HALLAZGOS.md](HALLAZGOS.md).

## Límites

- 26 preguntas: cada una mueve el MRR unos 0,04, así que diferencias pequeñas son ruido.
- El 22/22 de respuestas es una ejecución con temperatura 0. El proveedor no es perfectamente determinista y alguna vez devuelve respuestas vacías.
- Sin reranker ni reescritura de la pregunta. No he medido la latencia ni el coste por pregunta.
- En un PDF real usaría las coordenadas de cada palabra para separar columnas, no la posición de los caracteres.