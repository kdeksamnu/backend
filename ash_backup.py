from datetime import datetime
import hashlib
import os
import subprocess
import sys

# --- Configuration Constants ---
DB_PATH = os.getenv("ASH_LEDGER_DB", "ash_archive.db")
RCLONE_REMOTE = os.getenv("RCLONE_REMOTE", "gdrive")
REMOTE_TARGET_DIR = "MLAOS_Backends/AshArchive_Vault"

def compute_sha256(file_path: str) -> str:
    """Computes the SHA-256 hash of the target database for integrity verification."""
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

def backup_ledger():
    verify_rclone_installed()

    if not os.path.exists(DB_PATH):
        print(f"[Error] Database file not found at path: {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    print(f"[Ash Archive] Inspecting ledger substrate: {DB_PATH}")
    
    file_hash = compute_sha256(DB_PATH)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    versioned_name = f"ash_archive_{timestamp}_{file_hash[:8]}.db"

    print(f"[Ash Archive] SHA-256 Checksum: {file_hash}")
    print(f"[Ash Archive] Preparing upload to rclone remote '{RCLONE_REMOTE}:{REMOTE_TARGET_DIR}'...")

    mkdir_cmd = ["rclone", "mkdir", f"{RCLONE_REMOTE}:{REMOTE_TARGET_DIR}"]
    subprocess.run(mkdir_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    copy_cmd = ["rclone", "copyto", DB_PATH, f"{RCLONE_REMOTE}:{REMOTE_TARGET_DIR}/{versioned_name}"]
    result = subprocess.run(copy_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print(f"[Error] Rclone sync failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    latest_cmd = ["rclone", "copyto", DB_PATH, f"{RCLONE_REMOTE}:{REMOTE_TARGET_DIR}/latest_ash_archive.db"]
    subprocess.run(latest_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    print(f"[Success] Ledger successfully archived to Google Drive as '{versioned_name}'.")

if __name__ == "__main__":
    backup_ledger()
