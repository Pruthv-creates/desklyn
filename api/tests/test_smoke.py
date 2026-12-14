import shared

import api


def test_api_imports_and_sees_shared() -> None:
    # Proves the workspace link: api can import the shared package from ../shared.
    assert api.__name__ == "api"
    assert shared.__name__ == "shared"
