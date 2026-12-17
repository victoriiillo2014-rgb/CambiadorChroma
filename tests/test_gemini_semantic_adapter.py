from cambiador.deduplicador_semantico import deduplicate_semantic_sentences


def test_exact_repeated_sentence_is_removed_without_loading_model():
    sentence = "Conserva la identidad de BASE y no alteres su rostro."
    source = sentence + "\n\n" + sentence
    assert deduplicate_semantic_sentences(source) == sentence


def test_distinct_numbers_are_never_collapsed(monkeypatch):
    class FakeModel:
        def encode(self, sentences, **kwargs):
            return [[1.0, 0.0] for _ in sentences]

    monkeypatch.setattr(
        "cambiador.deduplicador_semantico._load_model",
        lambda: FakeModel(),
    )
    first = "Mantén las uñas con una longitud exacta de 5 milímetros."
    second = "Mantén las uñas con una longitud exacta de 8 milímetros."
    result = deduplicate_semantic_sentences(first + "\n" + second)
    assert first in result
    assert second in result


def test_similar_sentences_with_different_negation_are_preserved(monkeypatch):
    class FakeModel:
        def encode(self, sentences, **kwargs):
            return [[1.0, 0.0] for _ in sentences]

    monkeypatch.setattr(
        "cambiador.deduplicador_semantico._load_model",
        lambda: FakeModel(),
    )
    first = "No cambies nunca la identidad reconocible de BASE."
    second = "Cambia siempre la identidad reconocible de BASE."
    result = deduplicate_semantic_sentences(first + "\n" + second)
    assert first in result
    assert second in result



def test_semantic_duplicate_keeps_the_more_complete_sentence(monkeypatch):
    class FakeModel:
        def encode(self, sentences, **kwargs):
            return [[1.0, 0.0] for _ in sentences]

    monkeypatch.setattr(
        "cambiador.deduplicador_semantico._load_model",
        lambda: FakeModel(),
    )
    short = "No cambies la identidad de BASE."
    detailed = (
        "No cambies la identidad reconocible de BASE durante toda la "
        "edición de la imagen."
    )
    result = deduplicate_semantic_sentences(short + "\n" + detailed)
    assert detailed in result
    assert short not in result



def test_rule_analyzer_preserves_declared_priority_order():
    from cambiador.analizador_reglas import analyze_rule_priorities

    result = analyze_rule_priorities(
        "PRIORIDAD ABSOLUTA: conserva el rostro de BASE.\n"
        "Orden de construcción: aplica primero la anatomía."
    )
    assert len(result.priorities) == 2
    assert "PRIORIDAD ABSOLUTA" in result.priorities[0]


def test_rule_analyzer_detects_direct_opposition_in_same_scope():
    from cambiador.analizador_reglas import analyze_rule_priorities

    result = analyze_rule_priorities(
        "Conserva la pose de BASE.\n"
        "No conserves la pose de BASE."
    )
    assert result.contradictions


def test_rule_analyzer_does_not_confuse_different_reference_scopes():
    from cambiador.analizador_reglas import analyze_rule_priorities

    result = analyze_rule_priorities(
        "No conserves la ropa de BASE.\n"
        "Copia la ropa de la referencia."
    )
    assert not result.contradictions


def test_coverage_verifier_rejects_missing_instruction(monkeypatch):
    from cambiador.verificador_cobertura import verify_instruction_coverage

    class FakeModel:
        def encode(self, sentences, **kwargs):
            return [[1.0, 0.0] if "rostro" in sentence else [0.0, 1.0]
                    for sentence in sentences]

    monkeypatch.setattr(
        "cambiador.verificador_cobertura._load_model",
        lambda: FakeModel(),
    )
    original = (
        "Conserva siempre la identidad y el rostro reconocible de BASE.\n"
        "Reproduce exactamente la caída y orientación del cabello de referencia."
    )
    adapted = "Conserva siempre la identidad y el rostro reconocible de BASE."
    valid, missing = verify_instruction_coverage(original, adapted)
    assert not valid
    assert missing


def test_coverage_verifier_accepts_equivalent_preserved_instruction(monkeypatch):
    from cambiador.verificador_cobertura import verify_instruction_coverage

    class FakeModel:
        def encode(self, sentences, **kwargs):
            return [[1.0, 0.0] for _ in sentences]

    monkeypatch.setattr(
        "cambiador.verificador_cobertura._load_model",
        lambda: FakeModel(),
    )
    original = "Conserva siempre la identidad y el rostro reconocible de BASE."
    adapted = "Mantén siempre la identidad y la cara reconocible de BASE."
    valid, missing = verify_instruction_coverage(original, adapted)
    assert valid
    assert not missing



def test_rule_analyzer_distinguishes_background_pose_from_pose_reference():
    from cambiador.analizador_reglas import analyze_rule_priorities

    result = analyze_rule_priorities(
        "No uses la pose del fondo; usa la pose de pose.jpg."
    )
    assert not result.contradictions



def test_rule_analyzer_does_not_flag_conditional_base_fallback():
    from cambiador.analizador_reglas import analyze_rule_priorities

    result = analyze_rule_priorities(
        "Si no hay referencia de cabello, conserva el cabello de BASE.\n"
        "Cuando se seleccione cabello, no uses el cabello de BASE."
    )
    assert not result.contradictions
