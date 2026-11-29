"""Cycle 2 기본 config-registry 키 정의; Phase 2 §2/쟁점-01~06, P2/P5."""
CYCLE2_DEFAULT_KEYS = [
    {"namespace": "pretrain", "key_name": "loop.bleed_exclusion_counter_mode", "type": "string", "default": "separate", "allowed": ["separate", "shared"]},
    {"namespace": "pretrain", "key_name": "loop.data_wait_timeout_hours", "type": "int", "default": None, "nullable": True, "range": [1, 720]},
    {"namespace": "pretrain", "key_name": "loop.approval_wait_timeout_hours", "type": "int", "default": None, "nullable": True, "range": [1, 720]},
    {"namespace": "feeder", "key_name": "applicability.poll_interval_seconds", "type": "int", "default": 3600, "range": [300, 21600]},
    {"namespace": "feeder", "key_name": "applicability.jitter_seconds", "type": "int", "default": 600, "range": [0, 1800]},
    {"namespace": "feeder", "key_name": "applicability.cache_grace_hours", "type": "int", "default": 24, "range": [1, 168]},
    {"namespace": "golden_set", "key_name": "min_items_per_class", "type": "int", "default": 10, "range": [1, 1000]},
    {"namespace": "golden_set", "key_name": "require_distinct_creator_approver", "type": "bool", "default": True},
]
