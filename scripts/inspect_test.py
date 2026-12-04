import pathlib

test_file = pathlib.Path("tests/test_codex_entries.py")
if test_file.exists():
    print(test_file.read_text())
else:
    print("Test file not found in current directory. Ensure you are in /Users/kennethdallmier/backend")
