"""Cycle 3 storage 회귀 테스트; Phase 2 §3.1/§9.2, 쟁점-02, P6."""
import pytest
from app.storage.adapter import LocalFileSystemAdapter
from app.storage.object_key import image
from app.storage.exif import strip_exif

def test_put_get_delete(tmp_path):
    store=LocalFileSystemAdapter(tmp_path); result=store.put("objects/x.bin",b"abc")
    assert result=={"sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","byte_size":3}
    assert store.exists("objects/x.bin") and store.get("objects/x.bin")==b"abc"
    assert store.delete("objects/x.bin") and not store.delete("objects/x.bin")

def test_reject_path_traversal(tmp_path):
    with pytest.raises(ValueError): LocalFileSystemAdapter(tmp_path).put("../escape",b"x")

def test_image_key():
    assert image("a"*64)==f"objects/images/aa/{'a'*64}"
    with pytest.raises(ValueError): image("bad")

def test_strip_exif_removes_metadata():
    from PIL import Image
    from io import BytesIO
    source=BytesIO(); im=Image.new("RGB",(16,16)); exif=im.getexif(); exif[270]="private"; im.save(source,format="JPEG",exif=exif)
    original=source.getvalue(); cleaned=strip_exif(original,"image/jpeg")
    assert len(cleaned)!=len(original)
    with Image.open(BytesIO(cleaned)) as result: assert 270 not in result.getexif()

def test_reject_unsupported_mime():
    with pytest.raises(ValueError): strip_exif(b"x","image/gif")

def test_get_missing_object_raises(tmp_path):
    with pytest.raises(FileNotFoundError): LocalFileSystemAdapter(tmp_path).get("missing")

def test_scoped_object_key_rejects_traversal():
    from app.storage.object_key import golden
    with pytest.raises(ValueError): golden("..","event")
