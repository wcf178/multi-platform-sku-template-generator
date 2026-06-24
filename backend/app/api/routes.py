from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import OUTPUT_DIR
from app.core.generator import TemplateGenerator
from app.core.repository import JobRepository, MappingRepository, TemplateRepository

router = APIRouter(prefix="/api")
generator = TemplateGenerator()
template_repo = TemplateRepository()
mapping_repo = MappingRepository()
job_repo = JobRepository()


class GenerateRequest(BaseModel):
    platforms: List[str]


class TemplateSaveRequest(BaseModel):
    id: Optional[int] = 0
    platform_code: str
    name: str
    version: str = "v1.0"
    status: int = 1


class TemplateFieldsSaveRequest(BaseModel):
    fields: List[Dict[str, Any]]


class MappingSaveRequest(BaseModel):
    id: Optional[int] = 0
    mapping_code: str = ""
    platfom_code: str
    mapping_field: str
    origin_value: str
    mapped_value: str
    note: str = ""


class BatchDeleteRequest(BaseModel):
    ids: List[int]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/platforms")
def platforms():
    return {"data": template_repo.list_platforms()}


@router.get("/config-options")
def config_options():
    return {"data": template_repo.get_options()}


@router.get("/templates")
def templates(
    platform_code: str = "",
    name: str = "",
    status: str = "",
):
    return {
        "data": template_repo.list_templates(
            {
                "platform_code": platform_code,
                "name": name,
                "status": status,
            }
        )
    }


@router.post("/templates")
def save_template(request: TemplateSaveRequest):
    try:
        return {"data": template_repo.save_template(request.model_dump())}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/templates/{template_id}")
def delete_template(template_id: int):
    template_repo.delete_template(template_id)
    return {"data": True}


@router.get("/templates/{template_id}/fields")
def template_fields(template_id: int):
    return {"data": template_repo.list_template_fields(template_id)}


@router.post("/templates/{template_id}/fields")
def save_template_fields(template_id: int, request: TemplateFieldsSaveRequest):
    try:
        template_repo.save_template_fields(template_id, request.fields)
        return {"data": True}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/mappings")
def mappings(
    platfom_code: str = "",
    mapping_field: str = "",
    origin_value: str = "",
    mapped_value: str = "",
):
    return {
        "data": mapping_repo.list_mappings(
            {
                "platfom_code": platfom_code,
                "mapping_field": mapping_field,
                "origin_value": origin_value,
                "mapped_value": mapped_value,
            }
        )
    }


@router.post("/mappings")
def save_mapping(request: MappingSaveRequest):
    try:
        return {"data": mapping_repo.save_mapping(request.model_dump())}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/mappings/{mapping_id}")
def delete_mapping(mapping_id: int):
    mapping_repo.delete_mappings([mapping_id])
    return {"data": True}


@router.post("/mappings/batch-delete")
def batch_delete_mappings(request: BatchDeleteRequest):
    mapping_repo.delete_mappings(request.ids)
    return {"data": True}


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
