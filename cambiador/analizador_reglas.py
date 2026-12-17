"""Análisis determinista de prioridades y contradicciones en castellano.

No reescribe instrucciones ni resuelve conflictos por intuición. Detecta
oposiciones explícitas y conserva la jerarquía declarada por el texto fuente.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class RuleAnalysis:
    priorities: tuple[str, ...]
    contradictions: tuple[str, ...]


_CATEGORIES = (
    "rostro", "cara", "identidad", "cabello", "pelo", "peinado",
    "ropa", "prenda", "unas", "uñas", "calzado", "zapatos",
    "pose", "postura", "fondo", "escenario", "anatomia", "anatomía",
    "accesorio", "accesorios",
)
_PRIORITY = re.compile(
    r"\b(?:prioridad\s+(?:absoluta|global|máxima|principal)|"
    r"regla\s+absoluta|orden\s+de\s+construcción|"
    r"prevalece|prevalecerá|tiene\s+prioridad|"
    r"por\s+encima\s+de|antes\s+de)\b",
    re.IGNORECASE,
)
_DIRECTIVE = re.compile(
    r"\b(no\s+)?(conserv\w*|manten\w*|preserv\w*|sustit\w*|"
    r"reemplaz\w*|copi\w*|reproduc\w*|tom\w*|us\w*|ignor\w*|"
    r"elimin\w*|retir\w*)\b",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+|(?<=;)\s+")
_CONDITIONAL = re.compile(
    r"\b(?:si|cuando|siempre\s+que|en\s+caso\s+de|"
    r"salvo|excepto|a\s+menos\s+que|siempre\s+y\s+cuando)\b",
    re.IGNORECASE,
)


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(value.split())


def _polarity(verb: str, explicit_no: bool) -> str:
    verb = verb.casefold()
    positive_actions = ("conserv", "manten", "preserv", "us", "tom")
    negative_actions = ("ignor", "elimin", "retir", "sustit", "reemplaz")
    if verb.startswith(positive_actions):
        return "negative" if explicit_no else "positive"
    if verb.startswith(negative_actions):
        return "positive" if explicit_no else "negative"
    return "negative" if explicit_no else "positive"


def _scope(sentence: str) -> str:
    lowered = _norm(sentence)
    # Solo se usan como ámbito las fuentes de referencia, no las categorías.
    # Así "pose del fondo" y "pose.jpg" no se confunden.
    anchors = ("base", "referencia", "fondo", "pose.jpg", "mono.jpg")
    found = [anchor for anchor in anchors if re.search(rf"\b{re.escape(anchor)}\b", lowered)]
    return "|".join(found) if found else "general"


def analyze_rule_priorities(text: str) -> RuleAnalysis:
    source = str(text or "")
    priorities = tuple(
        line.strip()
        for line in source.splitlines()
        if line.strip() and _PRIORITY.search(line)
    )

    directives = []
    for sentence in _SENTENCE.split(source):
        for match in _DIRECTIVE.finditer(sentence):
            before = sentence[max(0, match.start() - 28):match.start()]
            explicit_no = bool(match.group(1)) or bool(
                re.search(r"\b(?:no|nunca|jamás|jamas|sin)\s*$", before, re.IGNORECASE)
            )
            after = sentence[match.end():]
            category = next(
                (item for item in _CATEGORIES if re.search(
                    rf"\b{re.escape(item)}\b", after, re.IGNORECASE
                )),
                None,
            )
            if category:
                directives.append((
                    (_norm(category), _scope(sentence)),
                    _polarity(match.group(2), explicit_no),
                    sentence.strip(),
                ))

    contradictions = []
    by_category = {}
    for (category, scope), polarity, sentence in directives:
        key = (category, scope)
        by_category.setdefault(key, {"positive": [], "negative": []})
        by_category[key][polarity].append(sentence)

    for (category, scope), polarities in by_category.items():
        # Las instrucciones condicionales pueden ser distintas sin contradecirse:
        # se conservan y no se bloquea el envío por una oposición aparente.
        positive = [
            item for item in polarities["positive"]
            if not _CONDITIONAL.search(item)
        ]
        negative = [
            item for item in polarities["negative"]
            if not _CONDITIONAL.search(item)
        ]
        if positive and negative:
            contradictions.append(
                f"Posible oposición explícita sobre «{category}» "
                f"(ámbito: {scope}): "
                f"{positive[0]} | {negative[0]}"
            )

    return RuleAnalysis(priorities=priorities, contradictions=tuple(contradictions))
