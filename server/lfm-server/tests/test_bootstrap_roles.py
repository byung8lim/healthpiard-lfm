from scripts.bootstrap_roles import SEED_ROLES

def test_role_seed_is_stable_and_contains_issue_roles():
    roles = {role["role_name"]: role["permissions"] for role in SEED_ROLES}
    assert set(roles) == {"feedback_verifier", "quality_owner", "golden_set_curator", "admin", "reviewer", "readonly"}
    assert "field_feedback.full_view" in roles["quality_owner"]
    assert roles["admin"] == ["*"]
