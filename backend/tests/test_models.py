import pytest

from app.models import NoteSelection, PublishRequest, TypeSelection


def test_custom_type_requires_text() -> None:
    selection = TypeSelection(mode="custom")
    with pytest.raises(ValueError):
        selection.validate_choice()


def test_note_selection_rejects_duplicates() -> None:
    with pytest.raises(ValueError):
        NoteSelection(note_ids=["a", "a"])


def test_publish_request_requires_explicit_confirmation() -> None:
    with pytest.raises(ValueError):
        PublishRequest(
            confirmed=False,
            title="测试标题",
            content="测试正文",
            images=["https://example.com/image.jpg"],
        )
