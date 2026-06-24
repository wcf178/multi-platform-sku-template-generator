import csv
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from app.config import OUTPUT_DIR, SAMPLE_SKU_PATH
from app.core.parsers import FieldParser
from app.core.repository import JobRepository, TemplateRepository
from app.core.strategies import make_strategy


def load_sample_skus() -> List[Dict[str, Any]]:
    return json.loads(SAMPLE_SKU_PATH.read_text(encoding="utf-8"))


class TemplateGenerator:
    def __init__(self) -> None:
        self.template_repo = TemplateRepository()
        self.job_repo = JobRepository()
        self.parser = FieldParser()

    def preview_skus(self) -> List[Dict[str, Any]]:
        return load_sample_skus()

    def generate(self, platforms: List[str], skus: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
        if not platforms:
            raise ValueError("请至少选择一个平台")

        source_skus = skus if skus is not None else load_sample_skus()
        job_no = self.job_repo.create_job(platforms, len(source_skus))
        result: Dict[str, Any] = {
            "job_no": job_no,
            "files": [],
            "failures": [],
        }

        try:
            for platform in platforms:
                try:
                    file_path = self.generate_platform_file(platform, source_skus, job_no)
                    result["files"].append(
                        {
                            "platform": platform,
                            "file_name": file_path.name,
                            "download_path": f"/api/download/{file_path.name}",
                        }
                    )
                except Exception as exc:
                    result["failures"].append(
                        {
                            "platform": platform,
                            "error": str(exc),
                        }
                    )

            zip_path = ""
            if result["files"]:
                zip_path = self.create_zip(job_no, result["files"])
                result["zip_file"] = {
                    "file_name": Path(zip_path).name,
                    "download_path": f"/api/download/{Path(zip_path).name}",
                }

            self.job_repo.finish_job(
                job_no=job_no,
                success_count=len(result["files"]),
                fail_count=len(result["failures"]),
                zip_path=zip_path,
                result=result,
            )
            return result
        except Exception as exc:
            self.job_repo.finish_job(
                job_no=job_no,
                success_count=len(result["files"]),
                fail_count=len(platforms) - len(result["files"]),
                zip_path="",
                result=result,
                error_message=str(exc),
            )
            raise

    def generate_platform_file(
        self, platform: str, skus: List[Dict[str, Any]], job_no: str
    ) -> Path:
        config = self.template_repo.get_template_config(platform)
        strategy = make_strategy(platform)
        rows = self.build_rows(config, strategy.before_generate(skus), strategy)
        if not rows:
            raise ValueError("没有可生成的数据，可能被平台策略过滤")

        template = config["template"]
        safe_time = datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = f"{job_no}-{template['platform_code']}-{safe_time}.csv"
        file_path = OUTPUT_DIR / file_name
        self.write_csv(file_path, rows)
        return file_path

    def build_rows(self, config: Dict[str, Any], skus: List[Dict[str, Any]], strategy: Any) -> List[Dict[str, Any]]:
        context = {
            "mappings": config["mappings"],
            "template": config["template"],
        }
        rows: List[Dict[str, Any]] = []
        for sku in skus:
            row: Dict[str, Any] = {}
            for field in config["fields"]:
                try:
                    row[field["field_label"]] = self.parser.parse(field, sku, context, strategy)
                except Exception as exc:
                    row[field["field_label"]] = f"解析失败: {exc}"
            rows.append(row)
        return rows

    def write_csv(self, file_path: Path, rows: List[Dict[str, Any]]) -> None:
        with file_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    def create_zip(self, job_no: str, files: List[Dict[str, str]]) -> str:
        zip_path = OUTPUT_DIR / f"{job_no}-templates.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for file_info in files:
                file_path = OUTPUT_DIR / file_info["file_name"]
                zip_file.write(file_path, arcname=file_info["file_name"])
        return str(zip_path)
