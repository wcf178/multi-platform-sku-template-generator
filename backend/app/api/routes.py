from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import OUTPUT_DIR
from app.core.generator import TemplateGenerator
from app.core.repository import JobRepository, TemplateRepository

router = APIRouter(prefix="/api")
generator = TemplateGenerator()
template_repo = TemplateRepository()
job_repo = JobRepository()


class GenerateRequest(BaseModel):
    platforms: List[str]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/platforms")
def platforms():
    return {"data": template_repo.list_platforms()}


@router.get("/skus")
def skus():
    return {"data": generator.preview_skus()}


@router.post("/generate")
def generate(request: GenerateRequest):
    try:
        return {"data": generator.generate(request.platforms)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/jobs")
def jobs():
    return {"data": job_repo.list_jobs()}


@router.get("/download/{file_name}")
def download(file_name: str):
    file_path = (OUTPUT_DIR / file_name).resolve()
    if OUTPUT_DIR.resolve() not in file_path.parents:
        raise HTTPException(status_code=400, detail="非法文件路径")
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path=Path(file_path), filename=file_name)
