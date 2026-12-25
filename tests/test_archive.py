import zipfile
import pytest
from agent_vault.archive import package_directory
from agent_vault.errors import VaultError

def test_zip_traversal_rejected(tmp_path):
    archive=tmp_path/"bad.zip"
    with zipfile.ZipFile(archive,"w") as z: z.writestr("../escape.txt","no")
    staging=tmp_path/"staging"; staging.mkdir()
    with pytest.raises(VaultError): package_directory(archive,staging)
    assert not (tmp_path/"escape.txt").exists()

def test_zip_package_is_staged(package,tmp_path):
    archive=tmp_path/"sample.zip"
    with zipfile.ZipFile(archive,"w") as z:
        for p in package.rglob("*"):
            if p.is_file(): z.write(p,p.relative_to(package).as_posix())
    staging=tmp_path/"staging"; staging.mkdir()
    result=package_directory(archive,staging)
    assert (result/"agent-skill.json").exists()


def test_zip_case_collision_rejected(tmp_path):
    archive = tmp_path / "case-collision.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("Skills/README.md", "one")
        z.writestr("skills/readme.md", "two")
    staging = tmp_path / "staging"
    staging.mkdir()
    with pytest.raises(VaultError, match="Case-colliding|Duplicate"):
        package_directory(archive, staging)

def test_zip_symlink_entry_rejected(tmp_path):
    import stat
    archive = tmp_path / "symlink.zip"
    info = zipfile.ZipInfo("link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(info, "target")
    staging = tmp_path / "staging"
    staging.mkdir()
    with pytest.raises(VaultError, match="Unsupported archive entry type"):
        package_directory(archive, staging)

def test_zip_file_directory_collision_rejected(tmp_path):
    archive = tmp_path / "collision.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("entry", "file")
        z.writestr("entry/child.txt", "child")
    staging = tmp_path / "staging"
    staging.mkdir()
    with pytest.raises(VaultError, match="path collision"):
        package_directory(archive, staging)


def test_oversized_compressed_archive_rejected_before_parsing(tmp_path):
    from agent_vault.archive import MAX_ARCHIVE_SIZE
    archive = tmp_path / "oversized.zip"
    with archive.open("wb") as stream:
        stream.seek(MAX_ARCHIVE_SIZE)
        stream.write(b"x")
    staging = tmp_path / "staging"
    staging.mkdir()
    with pytest.raises(VaultError, match="Compressed archive exceeds"):
        package_directory(archive, staging)
