-- P8: preserve optional transition metadata without changing ledger semantics.
ALTER TABLE pipeline_run_ledger ADD COLUMN detail JSON NULL;
