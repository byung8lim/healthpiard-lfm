"""Cycle 2 기본 config-registry 키 정의; Phase 2 §2/쟁점-01~06, P2/P5."""
# Cycle 1 기본 키 원본은 현재 저장소에 이관되지 않았다. bootstrap은 빈 목록도 허용한다.
RUNTIME_KEYS = {
    ("release", "min_class_accuracy"): ("float", 0.80, 0.0, 1.0),
    ("release", "min_release_class_count"): ("int", 2, 1, 100),
    ("release", "min_images_per_class"): ("int", 30, 1, 10000),
    ("release", "max_tflite_accuracy_drop"): ("float", 0.03, 0.0, 0.2),
    ("training", "target_accuracy"): ("float", 0.90, 0.0, 1.0),
    ("bleed", "min_sample_count"): ("int", 10, 1, 1000),
    ("bleed", "fp_ratio_threshold"): ("float", 0.15, 0.0, 1.0),
    ("feedback", "retention_days"): ("int", 3, 1, 365),
    ("feedback", "offline_window_hours"): ("int", 24, 1, 168),
}

CYCLE1_DEFAULT_KEYS = [
    *({"namespace": namespace, "key_name": key, "type": kind, "default": default,
       "range": [minimum, maximum]}
      for (namespace, key), (kind, default, minimum, maximum) in RUNTIME_KEYS.items()),
    {"namespace": "class", "key_name": "min_accuracy", "type": "float", "default": 0.80, "range": [0.0, 1.0]},
    {"namespace": "class", "key_name": "min_image_count", "type": "int", "default": 30, "range": [1, 1000000]},
    {"namespace": "release", "key_name": "min_class_count", "type": "int", "default": 2, "range": [1, 10000]},
]
PIPELINE_QUALITY_KEYS = [
    {"namespace": "pipeline", "key_name": "quality.min_blur_variance", "type": "int", "default": 50, "range": [1, 10000]},
    {"namespace": "pipeline", "key_name": "quality.brightness_range", "type": "array", "default": [0.15, 0.95]},
    {"namespace": "pipeline", "key_name": "quality.max_noise", "type": "float", "default": 0.3, "range": [0.0, 1.0]},
]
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

# Phase 1 §5, Phase 2 §4.3/§9.1/§9.6; P1/P2/P3/P4.
CYCLE2_DOMAIN_KEYS = [
    {"namespace": "bleed", "key_name": "formula_a.tau_f", "type": "float", "default": 0.20, "range": [0.0, 1.0]},
    {"namespace": "bleed", "key_name": "formula_a.tau_pair", "type": "float", "default": 0.10, "range": [0.0, 1.0]},
    {"namespace": "bleed", "key_name": "formula_a.min_support", "type": "int", "default": 30, "range": [1, 100000]},
    {"namespace": "release", "key_name": "device_agreement_threshold", "type": "float", "default": 0.95, "range": [0.0, 1.0]},
    {"namespace": "release", "key_name": "min_top1", "type": "float", "default": 0.80, "range": [0.0, 1.0]},
    {"namespace": "release", "key_name": "min_top3", "type": "float", "default": 0.70, "range": [0.0, 1.0]},
]

CYCLE6_WORKER_KEYS = [
    {"namespace": "evaluation", "key_name": "confidence_threshold", "type": "float", "default": None, "nullable": True, "range": [0.0, 1.0]},
    # v3 app/trainer/core.py:170,174; Cycle 6 A1 runtime configuration.
    {"namespace": "train", "key_name": "epochs", "type": "int", "default": 30, "range": [1, 500]},
    {"namespace": "train", "key_name": "learning_rate", "type": "float", "default": 0.001, "range": [0.0, 0.01]},
    {"namespace": "evaluation", "key_name": "min_top1_agreement", "type": "float", "default": 0.70, "range": [0.0, 1.0]},
    {"namespace": "evaluation", "key_name": "min_accuracy", "type": "float", "default": 0.70, "range": [0.0, 1.0]},
    {"namespace": "evaluation", "key_name": "min_top3", "type": "float", "default": 0.70, "range": [0.0, 1.0]},
]
