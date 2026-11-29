from scripts.bootstrap_roles import SEED_ROLES

def test_role_seed_is_stable_and_contains_issue_roles():
    assert [role["role_name"] for role in SEED_ROLES]==["feedback_verifier","quality_owner","golden_set_curator","admin"]
    assert "field_feedback.full_view" in SEED_ROLES[1]["permissions"]
    assert SEED_ROLES[-1]["permissions"]==["*"]
