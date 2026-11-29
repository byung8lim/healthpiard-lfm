"""로컬 객체 저장소 어댑터; Phase 2 §2.1/§3.1, 쟁점-02, P6/P8."""
from .adapter import LocalFileSystemAdapter, StorageAdapter

__all__ = ["LocalFileSystemAdapter", "StorageAdapter"]
