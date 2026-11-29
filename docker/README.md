# 로컬 통합 실행

저장소 루트에서 `docker compose -f docker/docker-compose.yml up --build`로 MySQL 8.4, FastAPI, Admin UI를 실행합니다. `.env`에서 `MYSQL_ROOT_PASSWORD`, `BOOTSTRAP_ADMIN_EMAIL`, `API_RATE_LIMIT_PER_MINUTE`, `CORS_ALLOW_ORIGINS`를 설정할 수 있습니다. 초기 admin 토큰은 서버 bootstrap stdout에 표시됩니다. 배포 환경에서는 기본 암호와 전체 origin 허용값을 교체해야 합니다.
