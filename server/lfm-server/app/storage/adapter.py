"""객체 저장소 계약과 로컬 파일시스템 구현; Phase 2 §2.1/§3.1, 쟁점-02, P6/P8."""
from abc import ABC, abstractmethod
from hashlib import sha256
from pathlib import Path, PurePosixPath

class StorageAdapter(ABC):
    """콘텐츠 해시와 크기를 반환하는 저장소 계약."""
    @abstractmethod
    def put(self, object_key: str, data: bytes) -> dict[str, object]: ...
    @abstractmethod
    def get(self, object_key: str) -> bytes: ...
    @abstractmethod
    def delete(self, object_key: str) -> bool: ...
    @abstractmethod
    def exists(self, object_key: str) -> bool: ...

class LocalFileSystemAdapter(StorageAdapter):
    """루트 밖 경로 접근을 차단하는 로컬 객체 저장소."""
    def __init__(self, root_dir: str | Path):
        self.root_dir = Path(root_dir).expanduser().resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        pure = PurePosixPath(key)
        if not key or pure.is_absolute() or ".." in pure.parts or "\\" in key:
            raise ValueError("invalid object key")
        target = (self.root_dir / Path(*pure.parts)).resolve()
        if not target.is_relative_to(self.root_dir): raise ValueError("object key escapes storage root")
        return target

    def put(self, object_key: str, data: bytes) -> dict[str, object]:
        if not isinstance(data, bytes): raise TypeError("data must be bytes")
        path = self._path(object_key); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"sha256": sha256(data).hexdigest(), "byte_size": len(data)}

    def get(self, object_key: str) -> bytes:
        return self._path(object_key).read_bytes()

    def delete(self, object_key: str) -> bool:
        path = self._path(object_key)
        try: path.unlink(); return True
        except FileNotFoundError: return False

    def exists(self, object_key: str) -> bool:
        return self._path(object_key).is_file()
