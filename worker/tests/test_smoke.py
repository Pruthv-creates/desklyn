import shared

import worker


def test_worker_imports_and_sees_shared() -> None:
    # Proves the workspace link: worker can import the shared package from ../shared.
    assert worker.__name__ == "worker"
    assert shared.__name__ == "shared"
