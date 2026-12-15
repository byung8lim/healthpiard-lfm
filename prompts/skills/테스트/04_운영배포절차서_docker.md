---
name: test-prod-deploy-docker
description: 운영환경 배포절차서 (Docker Compose) — 이미지 빌드, compose 파일 구성, 무중단 배포, 롤백
metadata:
  type: skill
  phase: 테스트
  deliverable: 운영배포절차서_Docker
  output_path: docs/산출물/테스트/운영배포절차서_docker.md
---

# 운영환경 배포절차서 (Docker Compose) 작성 스킬

## 목적
운영팀이 Docker Compose 기반으로 프로덕션 환경에 배포할 수 있도록 단계별 절차를 작성한다.

---

## 산출물 구조

### 1. 사전 요구사항

| 항목 | 최소 사양 |
|---|---|
| OS | Ubuntu 22.04 LTS |
| CPU | 4 vCPU 이상 |
| RAM | 8 GB 이상 (학습 워커: 16 GB 권장) |
| 디스크 | 100 GB 이상 (이미지 저장소 별도) |
| Docker | 24.0+ |
| Docker Compose | v2.20+ |

### 2. 이미지 빌드 및 Push

```bash
# 이미지 태그 (커밋 해시 사용)
export VERSION=$(git rev-parse --short HEAD)
export REGISTRY=your-registry.example.com

# 백엔드 빌드
docker build -t $REGISTRY/lfm-server:$VERSION ./server/lfm-server
docker push $REGISTRY/lfm-server:$VERSION

# 프론트엔드 빌드
docker build -t $REGISTRY/admin-web:$VERSION ./server/admin-web
docker push $REGISTRY/admin-web:$VERSION

# training-worker 빌드
docker build -t $REGISTRY/training-worker:$VERSION ./server/training-worker
docker push $REGISTRY/training-worker:$VERSION
```

### 3. docker-compose.prod.yml 구성

```yaml
version: "3.9"

services:
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/certs:/etc/nginx/certs:ro
    depends_on:
      - lfm-server
      - admin-web
    restart: unless-stopped

  admin-web:
    image: ${REGISTRY}/admin-web:${VERSION}
    environment:
      - VITE_API_BASE_URL=https://your-domain.com
    restart: unless-stopped

  lfm-server:
    image: ${REGISTRY}/lfm-server:${VERSION}
    env_file:
      - .env.prod
    environment:
      - DATABASE_URL=postgresql://lfm:${DB_PASSWORD}@postgresql:5432/lfm_db
    depends_on:
      postgresql:
        condition: service_healthy
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  training-worker:
    image: ${REGISTRY}/training-worker:${VERSION}
    env_file:
      - .env.prod
    environment:
      - DATABASE_URL=postgresql://lfm:${DB_PASSWORD}@postgresql:5432/lfm_db
    volumes:
      - file_data:/data/images
      - model_data:/data/models
    depends_on:
      - postgresql
    restart: unless-stopped

  postgresql:
    image: postgres:15
    environment:
      - POSTGRES_USER=lfm
      - POSTGRES_PASSWORD=${DB_PASSWORD}
      - POSTGRES_DB=lfm_db
    volumes:
      - pg_data:/var/lib/postgresql/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U lfm"]
      interval: 10s
      retries: 5

volumes:
  pg_data:
  file_data:
  model_data:
```

### 4. 환경변수 파일 (.env.prod)

```bash
# .env.prod (서버에서 직접 생성 — 절대 Git 커밋 금지)
BEARER_TOKEN=<운영용-강력한-토큰>
DB_PASSWORD=<강력한-DB-패스워드>
FILE_STORAGE_PATH=/data/images
MODEL_STORAGE_PATH=/data/models
LOG_LEVEL=INFO
REGISTRY=your-registry.example.com
VERSION=<배포 버전>
```

### 5. 초기 배포 절차

```bash
# 1. 서버 접속 후 작업 디렉토리 준비
mkdir -p /opt/lfm && cd /opt/lfm

# 2. 설정 파일 복사
scp docker-compose.prod.yml user@server:/opt/lfm/
scp .env.prod user@server:/opt/lfm/   # 보안 채널로 전송

# 3. DB 초기화 (최초 1회)
docker compose -f docker-compose.prod.yml run --rm lfm-server \
  python -m app.db.migrate

# 4. 서비스 기동
docker compose -f docker-compose.prod.yml up -d

# 5. 기동 확인
docker compose -f docker-compose.prod.yml ps
curl https://your-domain.com/health
```

### 6. 업데이트 배포 절차 (무중단)

```bash
# 1. 새 이미지 Pull
export VERSION=<새 버전>
docker compose -f docker-compose.prod.yml pull lfm-server admin-web training-worker

# 2. 순차 재기동 (nginx는 마지막)
docker compose -f docker-compose.prod.yml up -d --no-deps lfm-server
sleep 10
docker compose -f docker-compose.prod.yml up -d --no-deps admin-web training-worker

# 3. 헬스체크 확인
curl https://your-domain.com/health
```

### 7. 롤백 절차

```bash
# 이전 버전으로 롤백
export VERSION=<이전 버전 태그>
docker compose -f docker-compose.prod.yml up -d --no-deps lfm-server admin-web training-worker
```

### 8. 백업 절차

```bash
# DB 백업 (일일 cron 권장)
docker compose exec postgresql pg_dump -U lfm lfm_db > backup_$(date +%Y%m%d).sql

# 모델 아티팩트 백업
tar -czf model_backup_$(date +%Y%m%d).tar.gz /data/models
```

---

## 완료 판단 기준

- [ ] docker-compose.prod.yml 모든 서비스 포함
- [ ] 환경변수 목록 완전 (`DB_PASSWORD`, `BEARER_TOKEN` 등)
- [ ] 롤백 절차 명시
- [ ] 백업 절차 명시

## 출력 경로
`docs/산출물/테스트/운영배포절차서_docker.md`
