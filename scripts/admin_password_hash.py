"""Generate a Render administrator password verifier interactively."""

import getpass
import hashlib
import secrets


def main():
    password = getpass.getpass("Administrator password (at least 16 characters): ")
    confirmation = getpass.getpass("Confirm administrator password: ")
    if len(password) < 16 or password != confirmation:
        raise SystemExit("The passwords must match and be at least 16 characters.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    print(f"pbkdf2-sha256${salt.hex()}${digest.hex()}")


if __name__ == "__main__":
    main()
