"""환경 설정 기반 CORS 정책."""
import os
from fastapi.middleware.cors import CORSMiddleware

def configure_cors(app):
    origins = [item.strip() for item in os.environ.get("CORS_ALLOW_ORIGINS", "*").split(",") if item.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials="*" not in origins, allow_methods=["*"], allow_headers=["*"])
