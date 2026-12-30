# -*- coding: utf-8 -*-
"""Keenable 最后兜底回归测试（2026-12-30 日报新闻面全盲）。

根因两层：
1. pipeline / market_review_runtime 构造 SearchService 时漏传 keenable_keys，
   Keenable 根本不在 provider 列表里（只有 get_search_service 单例传了）。
2. search_comprehensive_intel 每维度只轮一个引擎，失败/零命中不换引擎；
   额度用尽的 SerpAPI 以 success+0 条返回，维度直接空白。
"""

import sys
import unittest
from datetime import date
from unittest.mock import MagicMock

if "newspaper" not in sys.modules:
    mock_np = MagicMock()
    mock_np.Article = MagicMock()
    mock_np.Config = MagicMock()
    sys.modules["newspaper"] = mock_np

from src.search_service import (
    KeenableSearchProvider,
    SearchResponse,
    SearchResult,
    SearchService,
    TavilySearchProvider,
)


def _empty(provider):
    return SearchResponse(query="q", results=[], provider=provider, success=True)


def _hit(provider):
    return SearchResponse(
        query="q",
        results=[
            SearchResult(
                title="贵州茅台 600519 最新消息",
                snippet="贵州茅台发布最新公告，业绩保持增长。",
                url="https://example.com/news/1",
                source="example.com",
                published_date=date.today().isoformat(),
            )
        ],
        provider=provider,
        success=True,
    )


class KeenableFallbackTestCase(unittest.TestCase):
    def _service(self):
        service = SearchService(
            keenable_keys=["dummy-keenable"],
            tavily_keys=["dummy-tavily"],
        )
        return service

    def test_keenable_is_last_provider(self):
        service = self._service()
        self.assertIsInstance(service._providers[-1], KeenableSearchProvider)

    def test_comprehensive_intel_falls_back_to_keenable_on_empty(self):
        service = self._service()
        calls = []
        for provider in service._providers:
            def fake_search(query, max_results=5, days=7, _p=provider, **kw):
                calls.append(_p.name)
                if isinstance(_p, KeenableSearchProvider):
                    return _hit(_p.name)
                return _empty(_p.name)  # 额度用尽式 success+0 条
            provider.search = fake_search

        results = service.search_comprehensive_intel(
            stock_code="600519", stock_name="贵州茅台", max_searches=2
        )
        self.assertTrue(results)
        for resp in results.values():
            self.assertEqual(resp.provider, "Keenable")
            self.assertTrue(resp.results)
        self.assertIn("Keenable", calls)

    def test_format_intel_report_declares_news_unavailable_when_all_empty(self):
        service = self._service()
        report = service.format_intel_report(
            {"latest_news": _empty("Tavily"), "risk_check": _empty("SerpAPI")},
            "贵州茅台",
        )
        self.assertIn("新闻面不可用", report)
        self.assertIn("不等于没有新闻", report)

    def test_pipeline_and_market_review_pass_keenable_keys(self):
        # 源码级锁定：两个构造点都必须传 keenable_keys，防止再次漏传。
        import pathlib

        root = pathlib.Path(__file__).resolve().parent.parent
        for rel in ("src/core/pipeline.py", "src/core/market_review_runtime.py"):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertIn("keenable_keys=", text, rel)


if __name__ == "__main__":
    unittest.main()
