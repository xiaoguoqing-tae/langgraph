import pytest

from app.models import NoteSelection, TypeSelection


def test_custom_type_requires_text() -> None:
    selection = TypeSelection(mode="custom")
    with pytest.raises(ValueError):
        selection.validate_choice()


def test_note_selection_rejects_duplicates() -> None:
    with pytest.raises(ValueError):
        NoteSelection(note_ids=["a", "a"])
