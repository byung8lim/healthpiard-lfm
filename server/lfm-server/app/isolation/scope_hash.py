"""격리 범위의 결정적 해시 계산; Phase 2 §6.4, 쟁점-03, P6."""
import hashlib
import json
import re
from uuid import UUID


def _canonical(items: list[dict], hash_field: str) -> tuple[bytes, int]:
    """UUID와 콘텐츠 해시를 검증하고 정렬된 canonical JSON을 만든다."""
    if not items:
        raise ValueError("범위 항목은 비어 있을 수 없습니다")
    normalized = []
    seen = set()
    for item in items:
        try:
            isolation_id = str(UUID(str(item["isolation_id"]))).lower()
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise ValueError("유효한 isolation UUID가 필요합니다") from exc
        digest = str(item.get(hash_field, ""))
        if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError(f"{hash_field}는 64자리 SHA-256이어야 합니다")
        if isolation_id in seen:
            raise ValueError("중복 isolation_id는 허용되지 않습니다")
        seen.add(isolation_id)
        normalized.append({"isolation_id": isolation_id, hash_field: digest.lower()})
    normalized.sort(key=lambda row: row["isolation_id"].encode("ascii"))
    return json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode("utf-8"), len(normalized)


def compute_scope_hash(items: list[dict]) -> tuple[str, int]:
    """isolation_id와 object_sha256를 이용해 범위 해시와 항목 수를 반환한다."""
    canonical, count = _canonical(items, "object_sha256")
    return hashlib.sha256(canonical).hexdigest(), count


def compute_content_manifest_hash(items: list[dict]) -> str:
    """isolation_id와 content_sha256를 분리해 콘텐츠 manifest 해시를 만든다."""
    canonical, _ = _canonical(items, "content_sha256")
    return hashlib.sha256(canonical).hexdigest()
