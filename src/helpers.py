import os


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(
            f"Missing required env var: {name} (set it in .env)"
        )
    return value
