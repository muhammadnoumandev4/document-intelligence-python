def test_hash_file_returns_sha256(tmp_path):
    from app.services.file_hash import hash_file

    sample_file = tmp_path / "sample.txt"
    sample_file.write_bytes(b"abc")

    result = hash_file(sample_file)

    assert result == (
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad"
    )