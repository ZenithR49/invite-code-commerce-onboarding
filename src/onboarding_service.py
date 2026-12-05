"""Invite-code gated onboarding for a small commerce community."""

from dataclasses import dataclass
import json
import os
import time
from typing import Any, Callable
from urllib import error, request


@dataclass(frozen=True)
class SignupRequest:
    email: str
    password: str
    name: str
    invite_code: str


@dataclass(frozen=True)
class SignupResult:
    accepted: bool
    message: str
    user_id: str | None = None


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(detail.get("message", code))
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, opener: Callable[..., Any] = request.urlopen):
        self.api_key = api_key
        self.opener = opener

    def create_user(self, signup: SignupRequest) -> dict[str, Any]:
        # The external capability used here is auth.user.create.
        body = {
            "email": signup.email,
            "password": signup.password,
            "name": signup.name,
            "metadata": {"invite_code": signup.invite_code},
            "vendor": "inhouse",
            "mode": "default_vendor",
            "idempotency_key": f"invite:{signup.email}:{signup.invite_code}",
        }
        return self._post("/v1/auth/user/create", body)

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        api_url = os.environ.get("INFRAI_API_URL", "https://api.infrai.cc")
        payload = json.dumps(body).encode("utf-8")
        for attempt in range(4):
            req = request.Request(
                api_url + path,
                data=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                response = self.opener(req, timeout=10)
                status = response.status
                headers = response.headers
                raw = response.read()
            except error.HTTPError as exc:
                status = exc.code
                headers = exc.headers
                raw = exc.read()
            except (error.URLError, TimeoutError) as exc:
                raise ConnectionError("Infrai request could not be sent") from exc

            if status == 429:
                delay = headers.get("Retry-After", str(2**attempt))
                time.sleep(float(delay))
                continue
            if status >= 500:
                if attempt == 3:
                    raise ConnectionError("Infrai service request failed")
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            return envelope.get("data", {})
        raise ConnectionError("Infrai service request failed")


class CommunityOnboarding:
    def __init__(self, client: InfraiClient, invite_codes: set[str]):
        self.client = client
        self.invite_codes = invite_codes

    def signup(self, signup: SignupRequest) -> SignupResult:
        if signup.invite_code not in self.invite_codes:
            return SignupResult(False, "Invite code is not accepted")
        data = self.client.create_user(signup)
        return SignupResult(True, "Welcome to the community", data.get("user_id"))


def service_from_environment(invite_codes: set[str]) -> CommunityOnboarding:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set INFRAI_API_KEY before starting the service")
    return CommunityOnboarding(InfraiClient(api_key), invite_codes)
