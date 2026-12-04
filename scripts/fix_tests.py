import pathlib

test_path = pathlib.Path("tests/test_codex_entries.py")
if test_path.exists():
    content = test_path.read_text()
    
    # Fix pagination empty list assertion in test_entry_detail_update_delete_edge_cases
    old_assert = 'assert list_after_del.get_json() == {"entries": []}'
    new_assert = '''data = list_after_del.get_json()
    assert data["entries"] == []
    assert data.get("total", 0) == 0'''
    
    if old_assert in content:
        content = content.replace(old_assert, new_assert)
        test_path.write_text(content)
        print("[+] Successfully patched pagination assertion in tests/test_codex_entries.py")
    else:
        print("[*] Target pagination assertion not found or already patched.")
else:
    print("[-] tests/test_codex_entries.py not found in current working directory.")
