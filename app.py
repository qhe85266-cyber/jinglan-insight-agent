"""Single local G3 research and comparison page."""

import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path

from comparison import DIMENSIONS, display_conclusion, markdown, run_comparison, safe_url
from urllib.parse import urlsplit

import streamlit as st


def validate_inputs(topic, raw_names):
    topic = topic.strip()
    names = [name.strip() for name in re.split(r"[,，、;；\n]+", raw_names) if name.strip()]
    if not topic:
        raise ValueError("请输入研究主题。")
    if not 2 <= len(names) <= 3:
        raise ValueError("请输入 2～3 个竞品，不能少于 2 个或超过 3 个。")
    normalized = [unicodedata.normalize("NFKC", name).casefold() for name in names]
    if len(set(normalized)) != len(names):
        raise ValueError("竞品名称不能重复（忽略大小写及全角差异）。")
    return topic, names


def invoke_researcher(topic, names):
    """Keep G1 calls in bounded subprocesses and retain the resulting evidence."""
    return run_comparison(topic, names)


ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "reports/g3/comparison.json"
LABELS = ("定位与功能", "商业模式", "差异化")
SAMPLE_CONCLUSIONS = {
    "Dify": ("用协作画布构建工作流和知识检索管线", "提供托管、企业自部署和开源社区版",
             "通过无代码界面集成模型和工具"),
    "FastGPT": ("支持知识库问答、可视化工作流和智能体编排",
                "历史样例引用第三方许可说明，商用条款需核对官网",
                "支持将工作流子图封装为工具"),
}
DESCRIPTIONS = (
    "目标用户、适用场景与主要能力。",
    "收费方式、版本与部署选项。",
    "支持差异判断的具体资料。",
)


def heading(title, subtitle):
    st.title(title)
    st.caption(subtitle)


def navigate(view):
    st.session_state.view = view
    st.session_state.pop("selected_source", None)


def remember_draft():
    st.session_state.draft = (st.session_state.topic, st.session_state.names)


def new_research():
    st.session_state.pop("pending", None)
    st.session_state.pop("comparison", None)
    navigate("form")


def validate_form():
    remember_draft()
    for key in ("pending", "comparison", "form_error"):
        st.session_state.pop(key, None)
    try:
        st.session_state.pending = validate_inputs(
            st.session_state.topic, st.session_state.names
        )
        navigate("confirm")
    except ValueError as error:
        st.session_state.form_error = str(error)


def research_form():
    heading("新建调研", "选择 2–3 个竞品，生成三维对比和逐项来源。")
    left, right = st.columns([1.9, 1], gap="medium")
    with left.container(border=True, key="research-form"):
        st.subheader("调研范围")
        topic, names = st.session_state.get("draft", ("", ""))
        if "topic" not in st.session_state:
            st.session_state.topic = topic
        if "names" not in st.session_state:
            st.session_state.names = names
        st.text_input("研究主题", key="topic", placeholder="例如：AI Agent 开发平台",
                      on_change=remember_draft)
        st.text_area("竞品名称（2–3 个）", key="names", placeholder="例如：Dify、FastGPT",
                     help="支持逗号、顿号、分号或换行分隔。", height=100, on_change=remember_draft)
        if st.session_state.get("form_error"):
            st.error(st.session_state.form_error)
        st.divider()
        note, action = st.columns([2.4, 1])
        note.caption("通过校验后，确认是否调用研究引擎。")
        action.button("开始调研", type="primary", on_click=validate_form, use_container_width=True)
    with right.container(border=True, key="report-explainer"):
        st.subheader("报告会包含什么")
        for label, description in zip(LABELS, DESCRIPTIONS):
            st.markdown(f"**{label}**")
            st.caption(description)
        st.divider()
        st.button("打开 Dify / FastGPT 示例", on_click=navigate, args=("sample",))


def confirm_research():
    topic, names = st.session_state.pending
    heading("确认研究范围", "输入已通过校验，尚未发起网络请求。")
    left, right = st.columns([1.9, 1], gap="medium")
    with left.container(border=True, key="confirm-form"):
        st.caption("已校验")
        st.subheader(topic)
        st.caption("竞品")
        st.write("、".join(names))
        st.divider()
        st.markdown("**调研维度**")
        st.caption("产品定位与功能 / 定价与商业模式 / 差异化特点")
        st.warning("调用研究引擎会使用模型凭证，可能产生费用，最长等待约 5 分钟。")
        use_official = False
        if os.environ.get("OPENROUTER_API_KEY", "").strip():
            from official_research import OFFICIAL_PAGES
            if all(name.casefold() in OFFICIAL_PAGES for name in names):
                use_official = st.checkbox("使用官网定向调研（备用）")
        back, action = st.columns([1.5, 1])
        back.button("返回编辑", on_click=new_research)
        start = action.button("确认并调用研究引擎", type="primary", use_container_width=True)
        if start:
            st.session_state.pop("pending")
            with st.status("研究中，请稍候…", expanded=True) as status:
                try:
                    if use_official:
                        st.session_state.comparison = run_comparison(topic, names, official=True)
                    else:
                        st.session_state.comparison = invoke_researcher(topic, names)
                except (TimeoutError, subprocess.TimeoutExpired):
                    status.update(label="研究超时", state="error")
                    st.session_state.form_error = "研究超过时间上限，请重新提交后重试。"
                    navigate("form")
                except Exception:
                    status.update(label="研究失败", state="error")
                    st.session_state.form_error = "研究引擎调用失败，请检查本机依赖、凭证和网络后重新提交。"
                    navigate("form")
                else:
                    st.session_state.pop("form_error", None)
                    navigate("report")
            st.rerun()
    with right.container(border=True, key="research-progress"):
        st.subheader("研究进度")
        st.caption("等待确认")
        for name, detail in (
            ("校验输入", "主题和竞品名称校验通过。"),
            ("检索公开资料", "确认后启动原研究引擎。"),
            ("匹配摘录并整理报告", "找不到依据的字段标为待核实。"),
        ):
            st.markdown(f"**{name}**")
            st.caption(detail)


def source_type(url):
    domain = urlsplit(url).hostname or ""
    if any(domain == site or domain.endswith("." + site)
           for site in ("dify.ai", "fastgpt.cn", "fastgpt.io")):
        return "产品官网"
    if domain.endswith((".github.io", "csdn.net")):
        return "第三方文章"
    return "网页来源"


def source_choices(field):
    if field["pending"] or field.get("fetch_status") != "excerpt_matched":
        return []
    return [url for url in field["source_urls"] if safe_url(url)]


def set_source(source):
    st.session_state.selected_source = source


def report_comparison(result):
    selected = st.session_state.get("selected_source")
    competitors = result["competitors"]
    left, right = st.columns([2.17, 1], gap="medium")
    with left.container(border=True, key="comparison-table"):
        st.subheader("三维对比")
        st.caption("点击字段下的来源查看对应摘录。")
        weights = [1.1] + [2.2] * len(competitors)
        with st.container(key="comparison-head"):
            columns = st.columns(weights)
            columns[0].markdown("**维度**")
            for column, competitor in zip(columns[1:], competitors):
                column.text(competitor["name"])
        number = 0
        for label, dimension in zip(LABELS, DIMENSIONS):
            st.divider()
            columns = st.columns(weights)
            columns[0].markdown(f"**{label}**")
            for column, competitor in zip(columns[1:], competitors):
                field = competitor["fields"][dimension]
                with column:
                    st.text(display_conclusion(field))
                    for url in source_choices(field):
                        number += 1
                        source = (number, competitor["name"], label, url, field["quote"])
                        st.button(f"{source_type(url)} {number}", key=f"source_{number}",
                                  type="primary" if selected == source else "secondary",
                                  on_click=set_source, args=(source,))
    with right.container(border=True, key="source-panel"):
        if selected:
            number, name, label, url, quote = selected
            title, close = st.columns([4, 1])
            title.subheader(f"来源 {number}")
            close.button("×", help="关闭来源", on_click=set_source, args=(None,))
            st.caption(source_type(url))
            st.text(f"{name} · {label}")
            st.caption(f"来源摘录 · {urlsplit(url).hostname}")
            with st.container(key="source-excerpt"):
                st.text(quote)
            st.caption("摘录来自该次调研。复用前请核对来源权威性与时效。")
            st.link_button("打开原文 ↗", url)
        else:
            st.subheader("核对出处")
            st.caption("点一下表格里的来源编号，在这里查看摘录、来源类型和原文链接。")
    st.info("核验范围　摘录匹配说明文字可追溯，来源权威性、时效与商业决策仍需复核。")


def report_view(result, sample=False):
    title, export = st.columns([4, 1])
    with title:
        names = " 与 ".join(item["name"] for item in result["competitors"])
        timestamp = result.get("created_at", "")[:10]
        mode = {"automatic": "自动检索", "official": "官网定向调研"}.get(result.get("research_mode"))
        kind = "历史样例" if sample else (mode or "本次调研")
        heading(result["topic"], " · ".join(filter(None, (names, timestamp, kind))))
    with export:
        st.download_button("下载 Markdown", data=markdown(result).encode("utf-8"),
                           file_name="competitor-comparison.md", mime="text/markdown",
                           type="primary", use_container_width=True)
    if all(field["pending"] for item in result["competitors"] for field in item["fields"].values()):
        st.warning("全部字段待核实：本次未获得可证实的逐项事实。")
    compare, advice, sources = st.tabs(("竞品对比", "研究建议", "全部来源"))
    with compare:
        report_comparison(result)
    with advice:
        st.caption("以下是调研建议，请结合原始来源人工复核。")
        for item in result.get("suggestions", []):
            st.text(item["text"] if isinstance(item, dict) else item)
    with sources:
        st.caption("包含报告的逐项出处、调研来源以及完整建议。")
        st.markdown(markdown(result))


def load_sample_report():
    result = json.loads(SAMPLE.read_text(encoding="utf-8"))
    for competitor in result["competitors"]:
        conclusions = SAMPLE_CONCLUSIONS.get(competitor["name"], ())
        for dimension, conclusion in zip(DIMENSIONS, conclusions):
            field = competitor["fields"][dimension]
            if not field["pending"]:
                field["conclusion"] = conclusion
    return result


def main():
    st.set_page_config(page_title="竞澜研究", layout="wide", initial_sidebar_state="expanded")
    st.html(ROOT / "assets/workbench.css")
    view = st.session_state.get("view", "form")
    result = st.session_state.get("comparison")
    if view == "confirm" and st.session_state.get("pending"):
        confirm_research()
    elif view == "sample":
        report_view(load_sample_report(), sample=True)
    elif view == "report" and result:
        report_view(result)
    else:
        research_form()
    with st.sidebar:
        st.markdown("## 竞澜研究")
        st.caption("竞品调研工作台")
        st.divider()
        st.button("新建调研", on_click=new_research, use_container_width=True,
                  type="primary" if view in {"form", "confirm"} else "secondary")
        st.button("示例报告", on_click=navigate, args=("sample",), use_container_width=True,
                  type="primary" if view == "sample" else "secondary")
        if result:
            st.button("本次报告", on_click=navigate, args=("report",), use_container_width=True)
        st.divider()
        st.caption("本地演示")
        st.link_button("查看项目源码 ↗", "https://github.com/qhe85266-cyber/jinglan-insight-agent")


if __name__ == "__main__":
    main()
