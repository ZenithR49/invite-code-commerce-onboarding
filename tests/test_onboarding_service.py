import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from onboarding_service import CommunityOnboarding, SignupRequest


class RecordingClient:
    def __init__(self):
        self.calls = []

    def create_user(self, signup):
        self.calls.append(signup)
        return {"user_id": "user_123"}


def test_unknown_invite_code_is_rejected_before_user_creation():
    client = RecordingClient()
    service = CommunityOnboarding(client, {"WELCOME-2026"})

    result = service.signup(SignupRequest("buyer@example.com", "secret", "Buyer", "NOPE"))

    assert result.accepted is False
    assert result.message == "Invite code is not accepted"
    assert client.calls == []
