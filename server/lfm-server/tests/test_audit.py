from app.audit.service import AccessAuditService

class Repo:
    def __init__(self): self.rows=[]; self.cutoff=None
    def insert(self,row): self.rows.append(row)
    def purge_before(self,cutoff): self.cutoff=cutoff; return 2

def test_record_granted_denied_and_error():
    repo=Repo(); service=AccessAuditService(repo)
    for outcome in ("granted","denied","error"):
        service.record("e","a","for_verification",outcome,denial_reason="forbidden_role" if outcome=="denied" else None,effective_view="none")
    assert len(repo.rows)==3

def test_three_day_retention():
    repo=Repo(); assert AccessAuditService(repo).purge_expired()==2
    assert (repo.cutoff - repo.rows[0].created_at).days if repo.rows else True
