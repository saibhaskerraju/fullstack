"""Tests for az_login.py. Nothing here signs in."""

from pathlib import Path

import az_login

TASKFILE = Path(__file__).parents[2] / "Taskfile.yml"


class Application:
    """Stands in for MSAL's application: answers with what it was asked."""

    def acquire_token_interactive(self, scopes: list[str], **kwargs: object) -> tuple:
        return scopes, kwargs


def test_every_sign_in_waits_on_the_given_port() -> None:
    az_login.use_port(Application, 1234)
    # az itself passes port=None, which means any free port.
    scopes, options = Application().acquire_token_interactive(
        ["scope"], port=None, prompt="select_account"
    )
    assert scopes == ["scope"]
    assert options == {"port": 1234, "prompt": "select_account"}


def test_the_task_publishes_that_port_on_this_computer_only() -> None:
    published = f"--publish 127.0.0.1:{az_login.PORT}:{az_login.PORT}\n"
    assert published in TASKFILE.read_text(encoding="utf-8")
