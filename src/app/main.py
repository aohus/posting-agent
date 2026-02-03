from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.routers import blog

app = FastAPI(
    title="Tree Blog Agent API",
    description="조경 기술자 및 나무의사를 위한 블로그 자동화 시스템",
    version="0.1.0"
)

# 1. Router Integration
# /api/v1/create-blog-from-pdf 로 엔드포인트가 생성됩니다.
app.include_router(blog.router, prefix="/api/v1", tags=["Blog Automation"])

# 2. Basic Health Check
@app.get("/health")
async def get_health_status() -> dict[str, str]:
    return {"status": "active", "service": "tree-blog-agent"}

# 3. Simple Browser UI (Optional)
@app.get("/", response_class=HTMLResponse)
async def read_root() -> str:
    """브라우저에서 직접 접속 시 보여줄 간단한 안내 페이지"""
    return """
    <html>
        <head><title>Tree Blog Agent</title></head>
        <body>
            <h1>Tree Blog Agent 가동 중</h1>
            <p>PDF 업로드 및 테스트는 <a href="/docs">Swagger UI(/docs)</a>에서 가능합니다.</p>
        </body>
    </html>
    """