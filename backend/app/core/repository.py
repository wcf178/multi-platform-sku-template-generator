import json
import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.db.database import db_session


def row_to_dict(row: Any) -> Dict[str, Any]:
    return dict(row) if row else {}


class TemplateRepository:
    def list_platforms(self) -> List[Dict[str, Any]]:
        with db_session() as conn:
            rows = conn.execute(
                """
                SELECT id, platform_code, name, version
                FROM third_sku_import_template
                WHERE status = 1 AND is_delete = 0
                ORDER BY platform_code ASC
                """
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    def get_template_config(self, platform_code: str) -> Dict[str, Any]:
        with db_session() as conn:
            template = conn.execute(
                """
                SELECT *
                FROM third_sku_import_template
                WHERE platform_code = ? AND status = 1 AND is_delete = 0
                """,
                (platform_code,),
            ).fetchone()
            if not template:
                raise ValueError(f"平台 {platform_code} 没有启用模板")

            fields = conn.execute(
                """
                SELECT *
                FROM third_sku_import_template_field
                WHERE template_id = ? AND is_delete = 0
                ORDER BY field_order ASC
                """,
                (template["id"],),
            ).fetchall()

            mapping_codes = [
                field["parse_key"]
                for field in fields
                if field["parse_type"] == "mapping" and field["parse_key"]
            ]

            mappings: Dict[str, Dict[str, str]] = {}
            if mapping_codes:
                placeholders = ",".join(["?"] * len(mapping_codes))
                rows = conn.execute(
                    f"""
                    SELECT mapping_code, origin_value, mapped_value
                    FROM third_sku_import_field_mapping
                    WHERE mapping_code IN ({placeholders}) AND is_delete = 0
                    """,
                    mapping_codes,
                ).fetchall()
                for row in rows:
                    mappings.setdefault(row["mapping_code"], {})[row["origin_value"]] = row[
                        "mapped_value"
                    ]

        return {
            "template": row_to_dict(template),
            "fields": [row_to_dict(field) for field in fields],
            "mappings": mappings,
        }


class JobRepository:
    def create_job(self, platforms: List[str], sku_count: int) -> str:
        job_no = f"JOB-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
        now = datetime.now().isoformat(timespec="seconds")
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO generation_job
                (job_no, platforms, sku_count, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (job_no, ",".join(platforms), sku_count, now),
            )
        return job_no

    def finish_job(
        self,
        job_no: str,
        success_count: int,
        fail_count: int,
        zip_path: str,
        result: Dict[str, Any],
        error_message: str = "",
    ) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with db_session() as conn:
            conn.execute(
                """
                UPDATE generation_job
                SET success_count = ?, fail_count = ?, zip_path = ?,
                    result_json = ?, error_message = ?, finished_at = ?
                WHERE job_no = ?
                """,
                (
                    success_count,
                    fail_count,
                    zip_path,
                    json.dumps(result, ensure_ascii=False),
                    error_message,
                    now,
                    job_no,
                ),
            )

    def list_jobs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with db_session() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM generation_job
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [row_to_dict(row) for row in rows]
