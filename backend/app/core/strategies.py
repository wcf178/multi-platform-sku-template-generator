from typing import Any, Dict, List


def to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class BasePlatformStrategy:
    code = "BASE"

    def before_generate(self, skus: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return skus

    def resolve_custom(self, key: str, sku: Dict[str, Any], context: Dict[str, Any]) -> Any:
        if key == "brand_name":
            brand = sku.get("brandName") or ""
            return "" if brand == "无" else brand
        if key == "declared_value_usd":
            return self.declared_value_usd(sku)
        if key == "contains_battery":
            return self.contains_battery(sku)
        if key == "length_in":
            return round(to_float(sku.get("goodsLength")) / 2.54, 2)
        if key == "width_in":
            return round(to_float(sku.get("goodsWidth")) / 2.54, 2)
        if key == "height_in":
            return round(to_float(sku.get("goodsHeight")) / 2.54, 2)
        if key == "weight_lb":
            return round(to_float(sku.get("goodsWeight")) * 2.205, 2)
        if key == "package_qty":
            return sku.get("packageNum") or 1
        raise ValueError(f"未知自定义解析 key: {key}")

    def declared_value_usd(self, sku: Dict[str, Any]) -> float:
        cost = to_float(sku.get("goodsCost"))
        if self.is_sub_sku(sku):
            main_costs = list((sku.get("mainMuliSkuArr") or {}).values())
            cost = to_float(main_costs[0]) if main_costs else cost
        declared_cny = cost if self.is_fitting(sku) else cost * 1.13
        return round(max(declared_cny / 7.2, 0.1), 2)

    def contains_battery(self, sku: Dict[str, Any]) -> str:
        text = " ".join(
            [
                str(sku.get("goodsName") or ""),
                str(sku.get("hsName") or ""),
                str(sku.get("hsNameEn") or ""),
                " ".join(sku.get("specialProperty") or []),
            ]
        ).lower()
        return "Yes" if ("电" in text or "battery" in text) else "No"

    def is_fitting(self, sku: Dict[str, Any]) -> bool:
        return sku.get("isFitting") == "是"

    def is_sub_sku(self, sku: Dict[str, Any]) -> bool:
        return bool(sku.get("mainMuliSkuArr"))


class YtStrategy(BasePlatformStrategy):
    code = "YT"


class LeStrategy(BasePlatformStrategy):
    code = "LE"

    def before_generate(self, skus: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [sku for sku in skus if not self.is_fitting(sku)]


class EdaStrategy(BasePlatformStrategy):
    code = "EDA"

    def declared_value_usd(self, sku: Dict[str, Any]) -> float:
        base_value = super().declared_value_usd(sku)
        return round(max(base_value, 1.0), 2)


def make_strategy(platform_code: str) -> BasePlatformStrategy:
    strategies = {
        "YT": YtStrategy,
        "LE": LeStrategy,
        "EDA": EdaStrategy,
    }
    strategy_cls = strategies.get(platform_code.upper())
    if not strategy_cls:
        raise ValueError(f"暂不支持平台: {platform_code}")
    return strategy_cls()
