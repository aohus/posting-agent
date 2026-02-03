import io
import os
from pathlib import Path

import google.generativeai as genai
from PIL import Image

from app.core.config import settings
from app.schemas.blog import BlogCreateResponse

genai.configure(api_key=settings.GOOGLE_API_KEY)
MODEL_NAME = 'gemini-3-flash-preview'
MD_OUTPUT_DIR = "/performances"
UPLOAD_BASE_DIR = "/uploads"


def _save_markdown(title: str, contents: str):
    """생성된 텍스트를 지정된 경로에 .md 파일로 저장합니다."""
    os.makedirs(MD_OUTPUT_DIR, exist_ok=True)
    # 파일명에 공백을 언더바로 변경하여 안전하게 저장
    safe_title = title.replace(" ", "_").replace("/", "_")
    file_path = Path(MD_OUTPUT_DIR) / f"{safe_title}.md"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(contents)
    return str(file_path)


def _process_and_copy_images(source_dir: str, post_title: str, filenames: list):
    """이미지를 리사이징/압축하여 웹 업로드 경로로 복사합니다."""
    safe_title = post_title.replace(" ", "_").replace("/", "_")
    target_dir = Path(UPLOAD_BASE_DIR) / safe_title
    os.makedirs(target_dir, exist_ok=True)

    for fname in filenames:
        source_path = Path(source_dir) / fname
        target_path = target_dir / fname

        if source_path.exists():
            with Image.open(source_path) as img:
                # 1. 해상도 낮추기 (가로 최대 1200px 수준)
                img.thumbnail((1200, 1200))
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # 2. 압축하여 저장 (quality=75, optimize=True)
                img.save(target_path, "JPEG", quality=75, optimize=True)
    
    return str(target_dir)


def _load_mandatory_guideline(file_path: str) -> str:
    """가이드라인 파일을 읽어옵니다."""
    # 컨테이너 내 절대 경로 확인을 위해 Path.cwd() 활용
    base_path = Path(__file__).resolve().parent.parent.parent
    full_path = base_path / file_path
    
    if not full_path.exists():
        raise FileNotFoundError(f"필수 가이드라인 파일이 없습니다: {full_path}")
    return full_path.read_text(encoding="utf-8")


def _get_images_from_dir(dir_path: str, max_images: int = 30):
    """디렉토리 내 이미지를 로드하고 최적화합니다."""
    valid_extensions = ('.jpg', '.jpeg', '.png', '.webp')
    path = Path(dir_path)
    
    if not path.is_dir():
        raise ValueError(f"유효하지 않은 디렉토리 경로입니다: {dir_path}")

    # 파일명 순 정렬 (시공 순서 유지)
    image_files = sorted([f for f in path.iterdir() if f.suffix.lower() in valid_extensions])
    
    optimized_images = []
    filenames = []
    
    # 균등 샘플링
    if len(image_files) > max_images:
        step = len(image_files) // max_images
        image_files = image_files[::step][:max_images]

    for img_path in image_files:
        try:
            img = Image.open(img_path)
            img.thumbnail((1024, 1024))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            optimized_images.append(img)
            filenames.append(img_path.name)
        except Exception as e:
            print(f"이미지 로드 실패: {img_path.name} - {e}")

    return optimized_images, filenames


async def generate_blog_from_directory(dir_path: str, metadata: dict, context: str = "") -> BlogCreateResponse:
    # 가이드라인 로드
    agent_persona = _load_mandatory_guideline(".ai/agents/landscape-consultant.md")
    content_skill = _load_mandatory_guideline(".ai/skills/content-strategy/SKILL.md")
    
    # 이미지 로드
    images, filenames = _get_images_from_dir(dir_path)

    # 2. 시스템 인스트럭션 구성 (준비운동 사진 필터링 지침 추가)
    system_rules = f"""
{agent_persona}

{content_skill}

<STRICT_FILTERING_RULES>
1. 시공 사례의 가치를 떨어뜨리는 '준비운동' 성격의 사진은 본문에서 제외한다.
   - 제외 대상: 작업자들의 안전 교육 및 준비 운동
2. '실제 공정'이 시작되는 순간부터 '완료'된 순간까지의 핵심적인 변화를 보여주는 사진 위주로 배치한다.
3. 사진 설명은 반드시 해당 사진에서 일어나는 '기술적 행위'에 집중한다.
</STRICT_FILTERING_RULES>
"""

    model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=system_rules
    )

    # 3. 유저 프롬프트
    user_msg = f"""
<METADATA>
{metadata}
</METADATA>

<CONTEXT>
{context}
</CONTEXT>

<IMAGE_FILENAMES>
{filenames}
</IMAGE_FILENAMES>

<TASK>
제공된 {len(images)}장의 사진 중 준비운동이나 단순 대기 사진은 과감히 무시하고, 
시공의 전문성과 공간의 변화를 가장 잘 보여주는 사진들만 선별하여 블로그를 작성하라.
반드시 YAML Frontmatter로 시작하고, 사진 파일명을 정확히 매칭하라.
</TASK>
"""

    response = await model.generate_content_async(
        [user_msg, *images],
        generation_config=genai.types.GenerationConfig(temperature=0.2)
    )
    
    generated_contents = response.text
    post_title = metadata.get("title", "unnamed_post")

    # 1) 마크다운 파일 생성
    md_file_path = _save_markdown(post_title, generated_contents)
    
    # 2) 이미지 리사이징 및 복사 (filenames는 _get_images_from_dir에서 얻은 리스트)
    images, filenames = _get_images_from_dir(dir_path)
    upload_path = _process_and_copy_images(dir_path, post_title, filenames)

    print(f"Deployment Complete: \nMD: {md_file_path}\nIMG: {upload_path}")

    return BlogCreateResponse(
        contents=generated_contents,
        image_list=filenames
    )