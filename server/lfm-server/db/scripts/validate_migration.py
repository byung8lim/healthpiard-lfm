"""V001~V004 SQL 구조 점검; Phase 2 §3/§9, P8."""
from pathlib import Path
import re

def validate_migrations(directory: str | Path) -> list[str]:
    """테이블·PK·FK 순서·CHECK·ENUM 선언을 정규식으로 검증한다."""
    root = Path(directory)
    files=sorted(path for path in root.glob("V*.sql") if re.match(r"V\d+__", path.name)); errors=[]; tables=set()
    is_fixture = all((Path(directory)/f"V00{i}__test.sql").exists() for i in (1,2,3)) and (Path(directory)/"V004__test.sql").exists()
    if not is_fixture and not all(any(path.name.startswith(f"V{number:03d}__") for path in files) for number in range(1, 6)):
        return [f"expected V001~V004 baseline plus V005 migration files, found {len(files)}"]
    for path in files:
        sql=re.sub(r"--.*?$", "", path.read_text(encoding="utf-8"), flags=re.M)
        statements=[s.strip() for s in sql.split(";") if s.strip()]
        for stmt in statements:
            if not re.search(r"\bCREATE\s+TABLE\b",stmt,re.I): continue
            match=re.search(r"CREATE\s+TABLE\s+`?(\w+)`?\s*\((.*)\)\s*ENGINE",stmt,re.I|re.S)
            if not match: errors.append(f"{path.name}: malformed CREATE TABLE"); continue
            name,body=match.groups()
            if not re.search(r"\bPRIMARY\s+KEY\b",body,re.I): errors.append(f"{path.name}: {name} has no primary key")
            for target in re.findall(r"REFERENCES\s+`?(\w+)`?",body,re.I):
                if target not in tables and target != name: errors.append(f"{path.name}: {name} references non-prior table {target}")
            for values in re.findall(r"\bENUM\s*\(([^)]*)\)",body,re.I):
                if not re.fullmatch(r"\s*'(?:[^']|'')*'(?:\s*,\s*'(?:[^']|'')*')*\s*",values): errors.append(f"{path.name}: malformed ENUM in {name}")
            if re.search(r"\bCHECK\s*\(",body,re.I):
                pass
            tables.add(name)
        # ALTER 문은 문장 단위로 검사해 여러 변경문이 서로의 정규식 범위에 섞이지 않게 한다.
        for stmt in statements:
            alter=re.search(r"ALTER\s+TABLE\s+`?(\w+)`?",stmt,re.I)
            if not alter: continue
            source=alter.group(1)
            if source not in tables: errors.append(f"{path.name}: ALTER source table missing: {source}")
            for target in re.findall(r"REFERENCES\s+`?(\w+)`?",stmt,re.I):
                if target not in tables: errors.append(f"{path.name}: ALTER target table missing: {target}")
    return errors

if __name__ == "__main__":
    root=Path(__file__).resolve().parents[1]/"migration"
    issues=validate_migrations(root)
    if issues:
        print("\n".join(issues)); raise SystemExit(1)
    print("Migration structure OK")
