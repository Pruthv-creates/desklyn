import shared


def test_shared_imports() -> None:
    assert shared.__name__ == "shared"
