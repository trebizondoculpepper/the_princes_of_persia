"""Gemini credentials for macOS. No command prints a credential."""

import argparse
import sys

if sys.platform == "darwin":
    import Security as sec
else:
    sec = None


class KeychainError(RuntimeError):
    pass


def _query(sync, account="Gemini"):
    if sec is None:
        raise KeychainError("macOS Keychain is required")
    query = {
        sec.kSecClass: sec.kSecClassGenericPassword,
        sec.kSecAttrService: "Princes of Persia",
        sec.kSecAttrAccount: account,
    }
    if sync:
        query[sec.kSecUseDataProtectionKeychain] = True
        query[sec.kSecAttrSynchronizable] = True
    return query


def _check(status):
    if status == -34018:
        raise KeychainError("Missing Keychain entitlement (-34018)")
    if status == -25299:
        raise KeychainError("Entry already exists, left unchanged")
    if status:
        raise KeychainError(f"Keychain OSStatus {status}")


def _read(sync, *, metadata, account="Gemini"):
    query = _query(sync, account)
    query[sec.kSecReturnAttributes if metadata else sec.kSecReturnData] = True
    status, result = sec.SecItemCopyMatching(query, None)
    if status == -25300:
        return None
    _check(status)
    if metadata and sync and not result.get(sec.kSecAttrSynchronizable):
        raise KeychainError("Synchronizable attribute missing")
    return result


def exists(*, sync: bool) -> bool:
    """Check visibility to this process without requesting password data."""
    return _read(sync, metadata=True) is not None


def lookup(*, sync: bool, account: str = "Gemini") -> bytes:
    """Return the selected key in memory without switching stores."""
    data = _read(sync, metadata=False, account=account)
    if data is None:
        raise KeychainError("No visible credential in selected store")
    return bytes(data)


def save(key: bytes, *, sync: bool) -> None:
    """Add only. SecItemAdd also protects against concurrent creation."""
    if not isinstance(key, bytes) or not key.strip():
        raise ValueError("Expected nonempty key bytes")
    query = _query(sync)
    query[sec.kSecValueData] = key
    status, _ = sec.SecItemAdd(query, None)
    _check(status)


def copy_to_sync() -> None:
    if exists(sync=True):
        raise KeychainError("Sync entry visible, left unchanged")
    save(lookup(sync=False), sync=True)
    if not exists(sync=True):
        raise KeychainError("Sync entry added but could not verify metadata")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["status", "copy"])
    args = parser.parse_args()
    try:
        if args.action == "copy":
            copy_to_sync()
        for label, sync in (("Local", False), ("Synchronizable", True)):
            print(label, "visible" if exists(sync=sync) else "not visible")
    except KeychainError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
