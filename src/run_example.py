import argparse

from onboarding_service import SignupRequest, service_from_environment


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("email", help="recipient email address")
    args = parser.parse_args()

    service = service_from_environment({"WELCOME-2026"})
    result = service.signup(
        SignupRequest(args.email, "choose-a-local-password", "Ari", "WELCOME-2026")
    )
    print(result.message)


if __name__ == "__main__":
    main()
