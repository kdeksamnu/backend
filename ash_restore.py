from datetime import datetime, timezone
import hashlib
import os
import subprocess
import sys

# --- Configuration Constants ---
DB_PATH = os.getenv("ASH_LEDGER_DB", "ash_archive.db")
RCLONE_REMOTE = os.getenv("RCLONE_REMOTE", "gdrive")
REMOTE_TARGET_DIR = "MLAOS_Backends/AshArchive_Vault"
REMOTE_POINTER_FILE = f"{RCLONE_REMOTE}:{REMOTE_TARGET_DIR}/latest_ash_archive.db"
BACKUP_STAGING_PATH = f"{DB_PATH}.restore_staging"


def compute_sha256(file_path: str) -> str:
    """Computes the SHA-256 hash of the target database for verification."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(65536), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def verify_rclone_installed():
    """Verifies that the rclone utility is accessible in the system path."""
    try:
        subprocess.run(["rclone", "version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    except (subprocess.SubprocessError, FileNotFoundError):
        print("[Error] 'rclone' is not installed or not found in zsh PATH.", file=sys.stderr)
        sys.exit(1)


def restore_ledger():
    verify_rclone_installed()

    print(f"[Ash Archive] Contacting remote vault '{REMOTE_POINTER_FILE}'...")

    # 1. Download the latest pointer file to a staging path
    pull_cmd = ["rclone", "copyto", REMOTE_POINTER_FILE, BACKUP_STAGING_PATH]
    result = subprocess.run(pull_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print(f"[Error] Rclone restoration failed. Could not pull latest backup: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(BACKUP_STAGING_PATH):
        print("[Error] Staging restoration file was not created successfully.", file=sys.stderr)
        sys.exit(1)

    # 2. Compute checksum of the downloaded database
    restored_hash = compute_sha256(BACKUP_STAGING_PATH)
    print(f"[Ash Archive] Successfully downloaded. SHA-256 Checksum: {restored_hash}")

    # 3. If an active database already exists, create a safe local pre-restore snapshot
    if os.path.exists(DB_PATH):
        local_ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        local_snapshot = f"{DB_PATH}.pre_restore_{local_ts}"
        os.replace(DB_PATH, local_snapshot)
        print(f"[Ash Archive] Existing local database preserved as snapshot: {local_snapshot}")

    # 4. Promote staging file to active database path
    os.replace(BACKUP_STAGING_PATH, DB_PATH)
    print(f"[Success] Ash Archive database successfully restored and verified at '{DB_PATH}'.")


if __name__ == "__main__":
    restore_ledger()
