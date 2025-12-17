import os


def _require_env(name: str) -> str:
    value = os.getenv(name)
    current_env = os.environ.copy()
    if value is None or value == "":
        raise Exception(
            f"Missing required env var '{name}'. Current env:\n{current_env}"
        )

    return value
