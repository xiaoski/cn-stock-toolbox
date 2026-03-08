from typing import Optional, Dict, Any
from core.cache_manager import CacheManager


class IndustryQuery:
    def __init__(self):
        self.cache = CacheManager()

    def get_industry(
        self, code: str, date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        return self.cache.get_or_cache_stock_industry(code, date)

    def format_industry(self, code: str, date: Optional[str] = None) -> str:
        industry_info = self.get_industry(code, date)

        if not industry_info:
            return f"未找到股票代码 {code} 的行业信息"

        lines = []
        lines.append("=" * 60)
        lines.append("股票行业查询")
        lines.append("=" * 60)
        lines.append(f"股票代码: {industry_info['code']}")
        if industry_info.get("name"):
            lines.append(f"股票名称: {industry_info['name']}")
        lines.append(f"所属行业: {industry_info['industry']}")
        if industry_info.get("classification"):
            lines.append(f"行业分类: {industry_info['classification']}")
        if industry_info.get("update_date"):
            lines.append(f"更新日期: {industry_info['update_date']}")
        lines.append(f"数据来源: {industry_info['source']}")
        lines.append("=" * 60)

        return "\n".join(lines)
