import shared

import evals


def test_evals_imports_and_sees_shared() -> None:
    assert evals.__name__ == "evals"
    assert shared.__name__ == "shared"
