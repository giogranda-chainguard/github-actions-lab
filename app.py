import platform
import sys

import requests


def main():
    print("Hello from a Chainguard-built image!!!!!!!")
    print(f"Python {platform.python_version()} on {platform.machine()}")
    print(f"requests {requests.__version__} (installed via Chainguard Libraries)")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
