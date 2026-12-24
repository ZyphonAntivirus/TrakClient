from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from getpass import getpass
from pathlib import Path

from Crypto.Cipher import Blowfish
from Crypto.Util.Padding import pad, unpad


SERVER_DIR = Path(__file__).resolve().parent
PASSWORD_DB_PATH = SERVER_DIR / "passworddb.json"
IV_HEX = "flaxclientinvslliosncuabjdhck"
HEX_AUTO_DELIMITER = re.compile(r"[^a-f0-9]|0x", re.IGNORECASE)


class AccountStoreError(Exception):
    """Raised when the account database cannot be read or parsed."""


class AuthenticationError(Exception):
    """Raised when the supplied username or password is not accepted."""


class AccountDataError(Exception):
    """Raised when decrypted account data does not match the expected format."""


def cyberchef_hex_to_bytes(value: str) -> bytes:
    """Decode Hex using CyberChef's automatic non-hex delimiters."""
    decoded = bytearray()
    for group in HEX_AUTO_DELIMITER.split(value):
        for index in range(0, len(group), 2):
            decoded.append(int(group[index : index + 2], 16))
    return bytes(decoded)


def load_password_database(database_path: Path = PASSWORD_DB_PATH) -> dict[str, str]:
    try:
        contents = database_path.read_text(encoding="utf-8")
        database = json.loads(contents)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AccountStoreError("Could not read a valid password database.") from error

    if not isinstance(database, dict) or not all(
        isinstance(username, str) and isinstance(ciphertext, str)
        for username, ciphertext in database.items()
    ):
        raise AccountStoreError("Password database must map usernames to ciphertext strings.")

    return database


def decrypt_account_payload(
    username: str,
    password: str,
    database_path: Path = PASSWORD_DB_PATH,
) -> str:
    database = load_password_database(database_path)
    encrypted_hex = database.get(username)
    if encrypted_hex is None:
        raise AuthenticationError("Invalid username or password.")

    key = cyberchef_hex_to_bytes(password)
    iv = cyberchef_hex_to_bytes(IV_HEX)
    if not 4 <= len(key) <= 56 or len(iv) != Blowfish.block_size:
        raise AccountStoreError("The password key or configured IV has an invalid Blowfish length.")

    try:
        ciphertext = bytes.fromhex(encrypted_hex)
    except ValueError as error:
        raise AccountStoreError("The account ciphertext is not valid hexadecimal.") from error
    if not ciphertext or len(ciphertext) % Blowfish.block_size:
        raise AccountStoreError("The account ciphertext has an invalid Blowfish block length.")

    try:
        decrypted = Blowfish.new(key, Blowfish.MODE_CBC, iv=iv).decrypt(ciphertext)
        plaintext = unpad(decrypted, Blowfish.block_size)
        return plaintext.decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise AuthenticationError("Invalid username or password.") from error


def authenticate(
    username: str,
    password: str,
    database_path: Path = PASSWORD_DB_PATH,
) -> dict[str, object]:
    plaintext = decrypt_account_payload(username, password, database_path)
    try:
        account = json.loads(plaintext)
    except json.JSONDecodeError as error:
        raise AccountDataError("Decrypted account data is not valid JSON.") from error

    if not isinstance(account, dict):
        raise AccountDataError("Decrypted account data must be a JSON object.")
    if account.get("username") != username or account.get("password") != password:
        raise AuthenticationError("Invalid username or password.")

    return account


def save_account(
    username: str,
    password: str,
    account: dict[str, object],
    database_path: Path = PASSWORD_DB_PATH,
) -> None:
    authenticate(username, password, database_path)
    if account.get("username") != username or account.get("password") != password:
        raise AuthenticationError("Account identity does not match the signed-in user.")

    database = load_password_database(database_path)
    if username not in database:
        raise AuthenticationError("Invalid username or password.")

    key = cyberchef_hex_to_bytes(password)
    iv = cyberchef_hex_to_bytes(IV_HEX)
    plaintext = json.dumps(account, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ciphertext = Blowfish.new(key, Blowfish.MODE_CBC, iv=iv).encrypt(
        pad(plaintext, Blowfish.block_size)
    )
    database[username] = ciphertext.hex()

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=database_path.parent,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(database, temporary_file, indent=2, ensure_ascii=False)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, database_path)
        temporary_path = None
    except (OSError, TypeError, ValueError) as error:
        raise AccountStoreError("Could not save the updated account database.") from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Test sign-in against Server/passworddb.json.")
    parser.add_argument("--username", help="Username (prompted if omitted)")
    parser.add_argument(
        "--decrypt-only",
        action="store_true",
        help="Print decrypted plaintext locally without checking account fields",
    )
    args = parser.parse_args()

    username = args.username or input("Username: ").strip()
    password = getpass("Password: ")

    try:
        if args.decrypt_only:
            print(decrypt_account_payload(username, password))
            return 0

        account = authenticate(username, password)
    except (AccountStoreError, AuthenticationError, AccountDataError) as error:
        print("Sign-in test failed: " + str(error), file=sys.stderr)
        return 1

    print("Sign-in successful for " + str(account["username"]) + ".")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
