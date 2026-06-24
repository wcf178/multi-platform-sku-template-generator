import json
import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.db.database import db_session


def row_to_dict(row: Any) -> Dict[str, Any]:
    return dict(row) if row else {}


PLATFORM_NAME_MAP = {
    "YT": "亿通",
    "LE": "乐歌",
    "EDA": "易达云",
}

PARSE_TYPE_MAP = {
    "direct": "直接取值",
    "static": "固定值",
    "mapping": "映射转换",
    "custom": "自定义逻辑",
}

MAPPING_FIELD_MAP = {
    "category": "产品线分类",
    "special_property": "特殊属性",
    "brand": "品牌",
}


def now_text() -> str:
    return datetime.now().strftime("%Y%m%d%H%M")


class TemplateRepository:
    def get_options(self) -> Dict[str, Dict[str, str]]:
        return {
            "platforms": PLATFORM_NAME_MAP,
            "parse_types": PARSE_TYPE_MAP,
            "mapping_fields": MAPPING_FIELD_MAP,
        }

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

    def list_templates(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        sql = """
            SELECT *
            FROM third_sku_import_template
            WHERE is_delete = 0
        """
        params: List[Any] = []
        if filters.get("platform_code"):
            sql += " AND platform_code = ?"
            params.append(filters["platform_code"])
        if filters.get("name"):
            sql += " AND name LIKE ?"
            params.append(f"%{filters['name']}%")
        if filters.get("status") not in (None, ""):
            sql += " AND status = ?"
            params.append(int(filters["status"]))
        sql += " ORDER BY id DESC"

        with db_session() as conn:
            rows = conn.execute(sql, params).fetchall()

        data = []
        for row in rows:
            item = row_to_dict(row)
            item["platform_name"] = PLATFORM_NAME_MAP.get(item["platform_code"], item["platform_code"])
            item["status_text"] = "启用" if item["status"] else "禁用"
            data.append(item)
        return data

    def save_template(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ["platform_code", "name"]
        for field in required_fields:
            if not payload.get(field):
                raise ValueError(f"{field} 不能为空")

        template_id = int(payload.get("id") or 0)
        status = int(payload.get("status", 1))
        version = payload.get("version") or "v1.0"
        now = now_text()

        with db_session() as conn:
            if template_id:
                conn.execute(
                    """
                    UPDATE third_sku_import_template
                    SET platform_code = ?, name = ?, version = ?, status = ?, updated_at = ?
                    WHERE id = ? AND is_delete = 0
                    """,
                    (
                        payload["platform_code"],
                        payload["name"],
                        version,
                        status,
                        now,
                        template_id,
                    ),
                )
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO third_sku_import_template
                    (platform_code, name, version, status, created_at, updated_at, is_delete)
                    VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        payload["platform_code"],
                        payload["name"],
                        version,
                        status,
                        now,
                        now,
                    ),
                )
                template_id = int(cursor.lastrowid)
        return {"id": template_id}

    def delete_template(self, template_id: int) -> None:
        with db_session() as conn:
            conn.execute(
                """
                UPDATE third_sku_import_template
                SET is_delete = 1, updated_at = ?
                WHERE id = ?
                """,
                (now_text(), template_id),
            )

    def list_template_fields(self, template_id: int) -> List[Dict[str, Any]]:
        with db_session() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM third_sku_import_template_field
                WHERE template_id = ? AND is_delete = 0
                ORDER BY field_order ASC, id ASC
                """,
                (template_id,),
            ).fetchall()
        data = [row_to_dict(row) for row in rows]
        for item in data:
            item["parse_type_name"] = PARSE_TYPE_MAP.get(item["parse_type"], item["parse_type"])
            item["is_required_text"] = "是" if item["is_required"] else "否"
        return data

    def save_template_fields(self, template_id: int, fields: List[Dict[str, Any]]) -> None:
        now = now_text()
        with db_session() as conn:
            conn.execute(
                """
                UPDATE third_sku_import_template_field
                SET is_delete = 1, updated_at = ?
                WHERE template_id = ?
                """,
                (now, template_id),
            )
            for index, field in enumerate(fields, start=1):
                field_order = int(field.get("field_order") or index)
                conn.execute(
                    """
                    INSERT INTO third_sku_import_template_field
                    (template_id, field_order, field_code, field_label, parse_type, parse_key,
                     is_required, default_value, created_at, updated_at, is_delete)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        template_id,
                        field_order,
                        field.get("field_code", ""),
                        field.get("field_label", ""),
                        field.get("parse_type", "custom"),
                        field.get("parse_key", ""),
                        int(field.get("is_required") or 0),
                        field.get("default_value", ""),
                        now,
                        now,
                    ),
                )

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


class MappingRepository:
    def list_mappings(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        sql = """
            SELECT *
            FROM third_sku_import_field_mapping
            WHERE is_delete = 0
        """
        params: List[Any] = []
        if filters.get("platfom_code"):
            sql += " AND platfom_code = ?"
            params.append(filters["platfom_code"])
        if filters.get("mapping_field"):
            sql += " AND mapping_field = ?"
            params.append(filters["mapping_field"])
        if filters.get("origin_value"):
            sql += " AND origin_value LIKE ?"
            params.append(f"%{filters['origin_value']}%")
        if filters.get("mapped_value"):
            sql += " AND mapped_value LIKE ?"
            params.append(f"%{filters['mapped_value']}%")
        sql += " ORDER BY id DESC"

        with db_session() as conn:
            rows = conn.execute(sql, params).fetchall()

        data = []
        for row in rows:
            item = row_to_dict(row)
            item["platform_name"] = PLATFORM_NAME_MAP.get(item["platfom_code"], item["platfom_code"])
            item["mapping_field_name"] = MAPPING_FIELD_MAP.get(item["mapping_field"], item["mapping_field"])
            data.append(item)
        return data

    def save_mapping(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ["mapping_field", "platfom_code", "origin_value", "mapped_value"]
        for field in required_fields:
            if not payload.get(field):
                raise ValueError(f"{field} 不能为空")

        mapping_id = int(payload.get("id") or 0)
        mapping_code = payload.get("mapping_code") or f"{payload['mapping_field']}_{payload['platfom_code']}"
        now = now_text()

        with db_session() as conn:
            if mapping_id:
                conn.execute(
                    """
                    UPDATE third_sku_import_field_mapping
                    SET mapping_code = ?, platfom_code = ?, mapping_field = ?,
                        origin_value = ?, mapped_value = ?, note = ?, updated_at = ?
                    WHERE id = ? AND is_delete = 0
                    """,
                    (
                        mapping_code,
                        payload["platfom_code"],
                        payload["mapping_field"],
                        payload["origin_value"],
                        payload["mapped_value"],
                        payload.get("note", ""),
                        now,
                        mapping_id,
                    ),
                )
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO third_sku_import_field_mapping
                    (mapping_code, platfom_code, mapping_field, origin_value, mapped_value,
                     note, created_at, updated_at, is_delete)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        mapping_code,
                        payload["platfom_code"],
                        payload["mapping_field"],
                        payload["origin_value"],
                        payload["mapped_value"],
                        payload.get("note", ""),
                        now,
                        now,
                    ),
                )
                mapping_id = int(cursor.lastrowid)
        return {"id": mapping_id, "mapping_code": mapping_code}

    def delete_mappings(self, ids: List[int]) -> None:
        if not ids:
            return
        placeholders = ",".join(["?"] * len(ids))
        with db_session() as conn:
            conn.execute(
                f"""
                UPDATE third_sku_import_field_mapping
                SET is_delete = 1, updated_at = ?
                WHERE id IN ({placeholders})
                """,
                [now_text(), *ids],
            )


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
