from unittest import TestCase
from unittest.mock import patch

from web_search import discover_sources


class WebSearchTests(TestCase):
    @patch("web_search.search_urls")
    def test_automatic_mode_returns_discovered_results_only(self, search):
        search.return_value = [
            "https://fastgpt.io/pricing",
            "https://docs.fastgpt.cn/new-workflow",
            "https://fastgpt.io.example.org/not-official",
        ]
        self.assertEqual(discover_sources("AI Agent 开发平台", "FastGPT"), [
            "https://fastgpt.io/pricing", "https://docs.fastgpt.cn/new-workflow",
        ])
        self.assertGreater(search.call_count, 1)

    @patch("web_search.search_urls", return_value=[])
    def test_search_failure_does_not_use_the_backup_url_list(self, _search):
        with self.assertRaisesRegex(RuntimeError, "NO_SEARCH_SOURCES"):
            discover_sources("AI Agent 开发平台", "FastGPT")
