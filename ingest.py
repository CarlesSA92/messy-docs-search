"""Paso 2: cargar el corpus, dividir cada tipo de documento a su manera y etiquetar los chunks."""
import csv
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from config import ALL_ROLES, ALLOWED_ROLES, CHUNKS_PATH, COLUMN_SPLIT, CORPUS_DIR


# ---------- 1. Texto (Markdown): por encabezado y bloque ----------

def split_markdown(text: str) -> list[tuple[str, str]]:
    """Devuelve (sección, texto) por cada bloque separado por una línea en blanco."""
    sections = []
    title = ""
    pending = ""  # bloque que termina en ':' y debe ir pegado al siguiente
    for block in re.split(r"\n\s*\n", text.strip()):
        block = block.strip()
        if not block:
            continue
        heading = re.fullmatch(r"#{1,6}\s+(.+)", block)
        if heading:
            title = heading.group(1).strip()
            continue
        if pending:
            block = pending + "\n\n" + block
            pending = ""
        if block.endswith(":"):
            pending = block
        else:
            sections.append((title, block))
    if pending:
        sections.append((title, pending))
    return sections


# ---------- 2. Tabla (CSV): una fila por chunk, repitiendo las cabeceras ----------

def split_table(text: str, source: str) -> list[tuple[str, str]]:
    rows = csv.DictReader(io.StringIO(text))
    sections = []
    for i, row in enumerate(rows, start=1):
        cells = " · ".join(f"{col}: {value}" for col, value in row.items())
        sections.append((f"fila {i}", f"Tabla {source} · {cells}"))
    return sections


# ---------- 3. Página a dos columnas: corregir el orden de lectura ----------

def fix_two_columns(text: str, split_at: int = COLUMN_SPLIT) -> str:
    """Corta cada línea en la posición de la columna derecha y lee primero
    toda la izquierda y después toda la derecha. Devuelve Markdown."""
    lines = text.splitlines()
    sep = next(i for i, line in enumerate(lines) if line.startswith("==="))
    title = lines[0].strip()
    left, right = [], []
    for line in lines[sep + 1:]:
        left.append(line[:split_at].rstrip())
        right.append(line[split_at:].strip())

    def to_markdown(column: list[str]) -> str:
        # Una línea toda en mayúsculas es el título de la columna.
        return "\n".join(
            f"## {l}" if l and l.upper() == l and any(c.isalpha() for c in l) else l
            for l in column
        )

    return f"# {title}\n\n{to_markdown(left)}\n\n{to_markdown(right)}"


# ---------- Etiquetas y salida ----------

def chunk_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    source = path.stem
    if path.suffix == ".csv":
        doc_type, sections = "table", split_table(text, source)
    elif path.suffix == ".txt":
        doc_type, sections = "two_column", split_markdown(fix_two_columns(text))
    else:
        doc_type, sections = "text", split_markdown(text)

    version = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    updated_at = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
    return [
        {
            "chunk_id": f"{source}#{n}",
            "source": path.name,
            "doc_type": doc_type,
            "section": section,
            "allowed_roles": ALLOWED_ROLES.get(source, ALL_ROLES),
            "version": version,
            "updated_at": updated_at,
            "text": chunk_text,
        }
        for n, (section, chunk_text) in enumerate(sections)
    ]


def ingest(corpus_dir: Path = CORPUS_DIR) -> list[dict]:
    chunks = []
    for path in sorted(corpus_dir.iterdir()):
        if path.suffix in {".md", ".csv", ".txt"}:
            chunks.extend(chunk_file(path))
    return chunks


def save(chunks: list[dict], out: Path = CHUNKS_PATH) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")


# ---------- Actualizar un documento sin reindexar todo ----------

def load_saved(path: Path = CHUNKS_PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def replace_source(chunks: list[dict], path: Path) -> list[dict]:
    """Quita TODOS los chunks del archivo y añade los de su versión actual.
    Si el archivo ya no existe, solo los quita (documento borrado)."""
    kept = [c for c in chunks if c["source"] != path.name]
    return kept + (chunk_file(path) if path.exists() else [])


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Uso: uv run python ingest.py corpus/storage-rates.csv
        path = Path(sys.argv[1])
        before = [c for c in load_saved() if c["source"] == path.name]
        chunks = replace_source(load_saved(), path)
        after = [c for c in chunks if c["source"] == path.name]
        save(chunks)
        old_v = before[0]["version"] if before else "—"
        new_v = after[0]["version"] if after else "borrado"
        print(f"{path.name}: {len(before)} chunks (versión {old_v}) → {len(after)} chunks (versión {new_v})")
        sys.exit()

    chunks = ingest()
    save(chunks)
    print(f"{len(chunks)} chunks guardados en {CHUNKS_PATH.relative_to(CHUNKS_PATH.parents[1])}")
    for c in chunks:
        preview = c["text"].replace("\n", " ")[:70]
        print(f"  {c['chunk_id']:<22} {c['doc_type']:<10} {preview}")