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
        "No cambies nunca la identidad reconocible de BASE bajo ninguna "
        "circunstancia durante la edición."
    )
    result = deduplicate_semantic_sentences(short + "\n" + detailed)
    assert detailed in result
    assert short not in result
