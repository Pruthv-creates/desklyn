import shared

import agent


def test_agent_imports_and_sees_shared() -> None:
    # Proves the workspace link: agent can import the shared package from ../shared.
    assert agent.__name__ == "agent"
    assert shared.__name__ == "shared"
