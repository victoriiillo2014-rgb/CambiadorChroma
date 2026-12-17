"""Detección conservadora de redundancias semánticas en castellano.

Sentence Transformers se utiliza únicamente para localizar frases casi equivalentes.
Nunca se eliminan frases con polaridad, cifras o categorías distintas. Cuando una
frase es claramente una versión más corta de otra, se conserva la más completa.
"""
from __future__ import annotations

import math
import re
import threading
import unicodedata

_MODEL_ID = "hiiamsid/sentence_similarity_spanish_es"
_MODEL = None
_MODEL_LOCK = threading.Lock()

_NEGATIONS = {
    "no", "nunca", "jamás", "jamas", "sin", "evita", "evitar", "prohibido",
    "impide", "impedir", "ni", "tampoco", "ningún", "ninguna", "ninguno",
}
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÜÑ¿¡])")
_WORDS = re.compile(r"\b[\wÁÉÍÓÚÜÑáéíóúüñ]+\b", re.UNICODE)
_NUMBERS = re.compile(r"\d+(?:[.,]\d+)?")
_CAPITAL_LABELS = re.compile(r"\b[A-ZÁÉÍÓÚÜÑ][A-Z0-9ÁÉÍÓÚÜÑ_-]{2,}\b")


def _normalise(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(_WORDS.findall(value))


def _load_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    with _MODEL_LOCK:
        if _MODEL is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "Falta la biblioteca sentence-transformers. Instala las dependencias de Cambiador."
                ) from exc
            try:
                _MODEL = SentenceTransformer(_MODEL_ID, device="cpu")
            except Exception as exc:
                raise RuntimeError(
                    "No se pudo cargar el modelo de similitud en castellano. "
                    "Comprueba la conexión a Internet para descargarlo la primera vez."
                ) from exc
    return _MODEL


def _tokens(value: str) -> set[str]:
    return set(_normalise(value).split())


def _same_safety_markers(left: str, right: str) -> bool:
    left_tokens = _tokens(left)
    right_tokens = _tokens(right)
    if left_tokens & _NEGATIONS != right_tokens & _NEGATIONS:
        return False
    if _NUMBERS.findall(left) != _NUMBERS.findall(right):
        return False
    if _CAPITAL_LABELS.findall(left) != _CAPITAL_LABELS.findall(right):
        return False
    return True


def _cosine(left, right) -> float:
    left_values = left.tolist() if hasattr(left, "tolist") else list(left)
    right_values = right.tolist() if hasattr(right, "tolist") else list(right)
    dot = sum(float(a) * float(b) for a, b in zip(left_values, right_values))
    left_norm = math.sqrt(sum(float(a) * float(a) for a in left_values))
    right_norm = math.sqrt(sum(float(b) * float(b) for b in right_values))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def deduplicate_semantic_sentences(text: str, threshold: float = 0.965) -> str:
    """Quita solo repeticiones muy probables y conserva la formulación más completa."""
    source = str(text or "")
    lines = source.splitlines()
    records = []
    exact_seen = set()

    for line_index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        pieces = _SENTENCE_SPLIT.split(stripped)
        for piece_index, piece in enumerate(pieces):
            sentence = piece.strip()
            if not sentence:
                continue
            normalised = _normalise(sentence)
            if len(normalised.split()) < 6:
                records.append((line_index, piece_index, sentence, False))
                continue
            if normalised in exact_seen:
                records.append((line_index, piece_index, sentence, True))
                continue
            exact_seen.add(normalised)
            records.append((line_index, piece_index, sentence, False))

    candidates = [
        index for index, (_line, _piece, sentence, removed) in enumerate(records)
        if not removed
        and 6 <= len(_normalise(sentence).split()) <= 350
    ]
    removed_indices = {
        index for index, (_line, _piece, _sentence, removed) in enumerate(records)
        if removed
    }

    if len(candidates) >= 2:
        model = _load_model()
        sentences = [records[index][2] for index in candidates]
        embeddings = model.encode(
            sentences,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        retained = []
        for position, record_index in enumerate(candidates):
            sentence = records[record_index][2]
            duplicate_of = None
            best_score = threshold
            for previous_position, previous_index in retained:
                previous_sentence = records[previous_index][2]
                if not _same_safety_markers(sentence, previous_sentence):
                    continue
                score = _cosine(embeddings[position], embeddings[previous_position])
                if score >= best_score:
                    best_score = score
                    duplicate_of = (previous_position, previous_index)

            if duplicate_of is None:
                retained.append((position, record_index))
                continue

            _previous_position, previous_index = duplicate_of
            current_words = len(_normalise(sentence).split())
            previous_words = len(_normalise(records[previous_index][2]).split())
            # Solo se sustituye si una formulación es claramente más completa.
            if current_words >= previous_words * 1.15:
                removed_indices.add(previous_index)
                retained = [
                    item for item in retained if item[1] != previous_index
                ]
                retained.append((position, record_index))
            elif previous_words >= current_words * 1.15:
                removed_indices.add(record_index)
            else:
                # Una similitud alta no demuestra por sí sola que dos matices sean
                # intercambiables: si su extensión es parecida, se conservan ambas.
                retained.append((position, record_index))

    kept_by_line = {}
    for index, (line_index, piece_index, sentence, _removed) in enumerate(records):
        if index not in removed_indices:
            kept_by_line.setdefault(line_index, []).append((piece_index, sentence))

    output = []
    for line_index, line in enumerate(lines):
        if not line.strip():
            output.append(line)
            continue
        kept = kept_by_line.get(line_index)
        if kept:
            output.append(" ".join(sentence for _piece, sentence in sorted(kept)))
        # Las líneas compuestas únicamente por una repetición se omiten.
    return "\n".join(output).rstrip()
