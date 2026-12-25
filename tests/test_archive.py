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
