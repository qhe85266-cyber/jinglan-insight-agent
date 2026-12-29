import json
from pathlib import Path
from unittest import TestCase

from comparison import PageText, markdown, display_conclusion
from official_research import clean_conclusion


class ReportConclusionsTest(TestCase):
    def test_navigation_is_removed_without_changing_body_words(self):
        parser = PageText()
        parser.feed(
            '<header><nav><a>首页</a></nav>登录</header>'
            '<main><h1>产品功能</h1><p>支持<strong>工作流</strong>编排。</p></main>'
            '<footer>切换语言</footer>'
        )
        rendered = "".join(parser.parts)
        self.assertIn("支持工作流编排。", rendered)
        for navigation in ("首页", "登录", "切换语言"):
            self.assertNotIn(navigation, rendered)

    def test_export_shows_conclusion_and_preserves_original_evidence(self):
        artifact = Path(__file__).resolve().parents[1] / "reports/g3/comparison.json"
        result = json.loads(artifact.read_text(encoding="utf-8"))
        result["research_mode"] = "automatic"
        field = result["competitors"][0]["fields"]["产品定位与功能"]
        field["conclusion"] = "在协作画布上构建工作流和知识管线"
        self.assertEqual(display_conclusion(field), field["conclusion"])
        table, evidence = markdown(result).split("## 核验摘录", 1)
        self.assertIn(field["conclusion"], table)
        self.assertNotIn("在统一协作画布上构建", table)
        self.assertIn("在统一协作画布上构建", evidence)
        self.assertEqual(clean_conclusion("每月 99 元", "基础版每月 99 元"), "每月 99 元")
        self.assertEqual(clean_conclusion("每月 199 元", "基础版每月 99 元"), "")

    def test_evidence_reuse_rejects_same_or_substantially_overlapping_quotes(self):
        from comparison import evidence_overlaps

        position = "FastGPT 提供可视化工作流，支持知识库检索。"
        self.assertTrue(evidence_overlaps(position, "FASTGPT提供可视化工作流、支持知识库检索"))
        self.assertTrue(evidence_overlaps(position, "支持知识库检索。"))
        self.assertFalse(evidence_overlaps(position, "可将工作流子图发布为工具供其他应用调用。"))

    def test_difference_requires_a_concrete_capability(self):
        from official_research import concrete_evidence

        self.assertFalse(concrete_evidence("企业级人工智能平台"))
        self.assertTrue(concrete_evidence("可将工作流子图发布为工具供其他应用调用，减少重复配置。"))
