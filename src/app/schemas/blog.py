from pydantic import BaseModel, ConfigDict


class BlogCreateRequest(BaseModel):
    task_name: str


class BlogCreateResponse(BaseModel):
    contents: str          # MD 파일로 바로 저장할 전체 내용
    image_list: list[str]  # 본문에 사용된 실제 이미지 파일명 목록

    model_config = ConfigDict(from_attributes=True)