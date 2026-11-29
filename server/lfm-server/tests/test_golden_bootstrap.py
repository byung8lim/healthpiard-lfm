from app.golden.service import bootstrap_from_hold_out_split
import pytest

class Result:
    def __init__(self,row=None): self.row=row
    def mappings(self): return self
    def first(self): return self.row
class Session:
    def execute(self,query,params):
        if 'SELECT * FROM dataset_snapshot' in str(query): return Result({'snapshot_id':'s','development_exposure_status':'exposed','state':'frozen'})
        return Result()

def test_bootstrap_rejects_exposed_snapshot():
    with pytest.raises(ValueError,match='isolated'):
        bootstrap_from_hold_out_split(Session(),'s',approver_id='operator')

def test_bootstrap_requires_existing_snapshot():
    class Missing(Session):
        def execute(self,query,params): return Result(None)
    with pytest.raises(LookupError): bootstrap_from_hold_out_split(Missing(),'missing',approver_id='operator')

def test_bootstrap_requires_frozen_isolated_snapshot():
    class Draft(Session):
        def execute(self,query,params): return Result({'snapshot_id':'s','development_exposure_status':'isolated','state':'draft'})
    with pytest.raises(ValueError,match='frozen'):
        bootstrap_from_hold_out_split(Draft(),'s',approver_id='operator')

def test_bootstrap_requires_approver():
    class Isolated(Session):
        def execute(self,query,params): return Result({'snapshot_id':'s','development_exposure_status':'isolated','state':'frozen'})
    with pytest.raises(ValueError,match='승인자'):
        bootstrap_from_hold_out_split(Isolated(),'s')
