from app.demo_data import notes_for_type, trend_types


def test_demo_types_are_distinct() -> None:
    items = trend_types()
    assert 4 <= len(items) <= 8
    assert len({item["type_id"] for item in items}) == len(items)
    assert all(item["sample_count"] > 0 for item in items)


def test_demo_notes_are_unique_and_capped() -> None:
    notes = notes_for_type("通勤公式拆解")
    assert len(notes) == 8
    assert len({note["note_id"] for note in notes}) == 8
    assert all(note["url"] for note in notes)
