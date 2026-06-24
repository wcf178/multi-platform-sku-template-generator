from typing import Any, Dict

from app.core.strategies import BasePlatformStrategy


class FieldParser:
    def parse(
        self,
        field: Dict[str, Any],
        sku: Dict[str, Any],
        context: Dict[str, Any],
        strategy: BasePlatformStrategy,
    ) -> Any:
        parse_type = field["parse_type"]
        parse_key = field["parse_key"]

        if parse_type == "direct":
            value = sku.get(parse_key, "")
        elif parse_type == "static":
            value = parse_key
        elif parse_type == "mapping":
            source_value = sku.get(field.get("mapping_field") or "productLineName", "")
            value = context["mappings"].get(parse_key, {}).get(source_value, "")
        elif parse_type == "custom":
            value = strategy.resolve_custom(parse_key, sku, context)
        else:
            raise ValueError(f"不支持的解析类型: {parse_type}")

        if value in ("", None):
            value = field.get("default_value", "")

        if field.get("is_required") and value in ("", None):
            raise ValueError(f"必填字段 {field['field_label']} 解析为空")

        return value
