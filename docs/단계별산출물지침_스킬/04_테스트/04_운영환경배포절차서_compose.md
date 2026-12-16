# 운영 환경 배포 절차서 — Docker Compose

## 1. 사전 조건

- [ ] 운영 서버 접속 권한 확인
- [ ] `.env.prod` 환경변수 파일 준비
- [ ] DB 백업 완료 (`pg_dump lfm_prod > backup_YYYYMMDD.sql`)
- [ ] 개발·스테이징 환경 테스트 통과

## 2. 배포 절차

```bash
# 1. 최신 코드 pull
git pull origin main

# 2. 이미지 빌드
docker compose -f docker-compose.prod.yml build

# 3. DB 백업 (배포 직전)
docker compose exec postgresql pg_dump -U lfm lfm_prod > backup_$(date +%Y%m%d_%H%M%S).sql

# 4. 서비스 재시작
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d

# 5. DB 마이그레이션
docker compose exec lfm-server alembic upgrade head

# 6. 헬스체크
curl -s https://lfm-admin.internal/health
```

## 3. 배포 후 검증

| 항목 | 확인 방법 | 기준 |
|---|---|---|
| API 응답 | `curl -s https://lfm-admin.internal/health` | `{"status": "ok"}` |
| DB 연결 | 로그 확인 | "Database connected" |
| 로그 에러 없음 | `docker compose logs --tail=100` | ERROR 0건 |

## 4. 롤백 절차

```bash
# 이전 버전 이미지로 롤백
docker compose -f docker-compose.prod.yml down
git checkout <이전 커밋>
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d

# DB 롤백 (필요 시)
alembic downgrade -1
```
