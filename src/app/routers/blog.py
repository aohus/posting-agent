import csv
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.blog import BlogCreateResponse
from app.services.pdf_blog_service import generate_blog_from_directory

router = APIRouter()


@router.post("/create-blog-from-dir", response_model=BlogCreateResponse)
async def create_blog_from_dir_endpoint(
    dir_path: str = Form(...),
    context: str = Form(...)
):
    # CSV 파일 경로 설정 (src/assets/worklist.csv)
    base_path = Path(__file__).resolve().parent.parent.parent
    csv_path = base_path / "assets" / "worklist.csv"
    
    metadata = None
    target_filename = Path(dir_path).name

    if not csv_path.exists():
         raise HTTPException(status_code=500, detail=f"Worklist CSV not found at {csv_path}")

    try:
        with open(csv_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # CSV의 '파일명' 컬럼과 입력된 dir_path의 폴더명 비교
                if row.get('파일명') and row['파일명'].strip() == target_filename:
                    metadata = {
                        "title": row.get('작업명', ''),
                        "year": row.get('연도', ''),
                        "job_main_category": row.get('작업분야', ''),
                        "site_type": row.get('대상지 분류', ''),
                        "client": row.get('대상지', ''),
                        "category": "조경식재/관리",
                        "thumbnail_url": "/images/hero-bg.jpg"
                    }
                    break
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading CSV: {str(e)}")

    if not metadata:
        raise HTTPException(status_code=404, detail=f"Metadata not found for directory: {target_filename}")

    try:
        return await generate_blog_from_directory(dir_path, metadata, context)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))