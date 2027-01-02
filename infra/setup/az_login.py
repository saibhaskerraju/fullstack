"""`az login` with a browser on the host, for an az that runs in a container.

Microsoft Entra's security defaults block the device codes az uses when it finds
no browser. Signing in with a browser sends the answer to a local port that az
picks at random, and a container can only publish a port known before it starts.
az has no option for the port, so this sets it and leaves the rest to az.
"""

import os
import runpy
import sys
from pathlib import Path

# The task publishes this port, on the host's own address only.
PORT = 8400
# az in this image brings its own packages.
AZ_PACKAGES = Path("/usr/lib64/az/lib")


def use_port(application: type, port: int) -> None:
    """Make every interactive sign-in of an MSAL application wait on one port."""
    sign_in = application.acquire_token_interactive

    def on_port(self: object, *args: object, **kwargs: object) -> object:
        return sign_in(self, *args, **{**kwargs, "port": port})

    application.acquire_token_interactive = on_port


def main() -> None:
    sys.path[:0] = [str(path) for path in AZ_PACKAGES.glob("python3*/site-packages")]
    from msal import PublicClientApplication

    use_port(PublicClientApplication, PORT)
    # The "browser" prints the link, for the person to open on the host.
    os.environ["BROWSER"] = "echo %s"
    sys.argv = ["az", "login", *sys.argv[1:]]
    runpy.run_module("azure.cli", run_name="__main__")


if __name__ == "__main__":
    main()
