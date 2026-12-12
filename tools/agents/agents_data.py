#!/usr/bin/env python3
"""agents_data.py — 从上游 fenixd 仓库的 agents/*.md 生成网站用的 Agent 清单。

单一数据源：.site-cache/fenixd/agents/*.md（build_site.py 的 sync_clone 已拉取）。
输出：每个 agent 的 slug / 阶段 / 角色键 / 提示词全文。中英名称由内置映射表提供，
未登记的新 agent 自动归入 "ops" 阶段并使用 slug 作为名称（不会因为上游新增而漏掉）。
"""
from __future__ import annotations
import re
from pathlib import Path

# 阶段顺序与中英标签（与首页 03 段的四阶段一致）
PHASES = ["gate", "implement", "verify", "selfheal", "ops", "knowledge"]

# 不在网站展示的上游 agent：knowledge-prehistoric 是一次性冷启动引导（无知识积累的
# 仓库上复原既有能力），不属于日常流转角色，按产品口径从阵容中剔除。
EXCLUDED = {"knowledge-prehistoric"}

# slug -> (阶段, 中文名, 英文名, 一句话中文, 一句话英文)
AGENTS: dict[str, tuple[str, str, str, str, str]] = {
    "spec-review": ("gate", "方案评审", "Spec Review",
        "只读评审 SPEC 三文档，从目的适配性、漏洞与回归风险三个维度给出放行与否决。",
        "Read-only review of the SPEC docs: goal fit, holes, regression risk."),
    "implementer": ("implement", "实现者", "Implementer",
        "在独立 worktree 中按任务清单逐条实现并自测，收工受交付物守卫对账。",
        "Implements every task in an isolated worktree; the deliverable guard reconciles on completion."),
    "fast-track": ("implement", "轻量实现", "Fast-Track",
        "把实现与验证合并为单次调用，小改动更快更省。",
        "Fuses implement and verify into a single call for small changes."),
    "code-fix": ("implement", "代码修复", "Code Fixer",
        "按批修复代码审查台账的待办条目，全量回归通过才合回主树。",
        "Batch-fixes open code-review ledger items; merges back only after full regression."),
    "verifier": ("verify", "验证者", "Verifier",
        "启动被测实例、执行验证场景、生成验证报告。",
        "Boots the instance under test, executes scenarios, produces the report."),
    "planner-plan": ("verify", "规划器", "Planner",
        "把 SPEC 转化为验证场景与行动计划。",
        "Turns the SPEC into verification scenarios and an action plan."),
    "planner-judge": ("verify", "门禁法官", "Gate Judge",
        "判定验证是否通过，决定 verified 或 bug-found。",
        "Decides whether verification passes: verified or bug-found."),
    "dispute-judge": ("verify", "争议法官", "Dispute Judge",
        "对实现者与验证者的声明争议做只读裁决。",
        "Read-only adjudication of claim disputes between implementer and verifier."),
    "administrator": ("selfheal", "自愈运维", "Administrator",
        "检测困境信号、诊断根因、尝试自动修复。",
        "Detects distress signals, diagnoses root causes, attempts automatic repair."),
    "arbiter": ("selfheal", "仲裁者", "Arbiter",
        "处置链第二级全局视野裁决，配额耗尽或冻结升级时接单。",
        "Second-level global adjudication; takes over on quota exhaustion or frozen escalation."),
    "self-review": ("ops", "自省", "Self-Review",
        "每日自动审查实现质量与配置一致性。",
        "Daily automated review of implementation quality and configuration consistency."),
    "evolution": ("ops", "自进化", "Evolution",
        "从自省报告提炼需求，批量产出进化 SPEC。",
        "Distills requirements from self-review reports and batch-produces evolution SPECs."),
    "code-review": ("ops", "代码审查", "Code Review",
        "周期性仓库级代码审查，问题沉淀为可追踪台账。",
        "Periodic repository-wide code review; issues settle into a traceable ledger."),
    "knowledge-distill": ("knowledge", "知识蒸馏", "Knowledge Distill",
        "SPEC 进入终态后，把仍然成立的业务规则蒸馏进项目知识真相源。",
        "After a SPEC reaches its terminal state, distills the still-valid rules into the knowledge source of truth."),
    "knowledge-audit": ("knowledge", "知识审计", "Knowledge Audit",
        "对知识真相源做定向审计，处置矛盾与重复。",
        "Targeted audit of the knowledge source of truth: resolves contradictions and duplicates."),
    "knowledge-backfill": ("knowledge", "知识回填", "Knowledge Backfill",
        "存量知识的全链蒸馏与能力聚合回填。",
        "Full-chain distillation and capability aggregation for existing knowledge."),
}

PHASE_LABEL = {
    "zh": {"gate": "立项门禁", "implement": "实现", "verify": "验证", "selfheal": "自愈", "ops": "运维", "knowledge": "知识"},
    "en": {"gate": "Gate", "implement": "Implement", "verify": "Verify", "selfheal": "Self-heal", "ops": "Ops", "knowledge": "Knowledge"},
}


def _excerpt(md: str, limit: int = 140) -> tuple[str, str]:
    """返回 (首行标题, 正文摘要)。首行若为 # 标题则取标题，否则取第一段。"""
    lines = [l.rstrip() for l in md.splitlines()]
    title = ""
    body_start = 0
    for i, l in enumerate(lines):
        if l.strip():
            if l.startswith("#"):
                title = l.lstrip("#").strip()
                body_start = i + 1
            break
    body = " ".join(l.strip() for l in lines[body_start:] if l.strip() and not l.startswith("#"))
    body = re.sub(r"\s+", " ", body)
    return title, (body[:limit] + "…" if len(body) > limit else body)


def load_agents(agents_dir: Path) -> list[dict]:
    """读取 agents/*.md，按阶段排序，返回网站用的清单。"""
    out = []
    for md in sorted(agents_dir.glob("*.md")):
        slug = md.stem
        if slug in EXCLUDED:
            continue
        phase, zh, en, dzh, den = AGENTS.get(slug, ("ops", slug, slug, "", ""))
        text = md.read_text(encoding="utf-8")
        title, excerpt = _excerpt(text)
        out.append({
            "slug": slug, "phase": phase, "name_zh": zh, "name_en": en,
            "desc_zh": dzh or excerpt, "desc_en": den or excerpt,
            "title": title or slug, "prompt": text, "lines": text.count("\n") + 1,
        })
    out.sort(key=lambda a: (PHASES.index(a["phase"]), a["slug"]))
    return out


def render_cards(agents: list[dict], prefix: str = "home") -> str:
    """生成首页 03 段的卡片 HTML。每张卡片带 data-agent-slug，点击弹出提示词。"""
    icons = {
        "gate": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
        "implement": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
        "verify": '<path d="M10 2v7.31"/><path d="M14 9.3V1.99"/><ellipse cx="16" cy="18" rx="2" ry="1"/><path d="M8.9 8.9c-.6.6-1.5.9-2.4.7"/><circle cx="12" cy="12" r="10"/>',
        "selfheal": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
        "ops": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
        "knowledge": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    }
    cards = []
    for i, a in enumerate(agents, 1):
        cards.append(
            '<div class="cell agent" data-agent-slug="%s" data-proto-id="%s-agent-%s" role="button" tabindex="0" aria-haspopup="dialog">'
            '<div class="ahead"><div class="face"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></div>'
            '<div class="atext"><div class="meta"><span class="code">AG-%02d</span><span class="phase" data-agent-phase="%s" data-i18n="agent.%s.phase">%s</span></div>'
            '<h3 data-i18n="agent.%s.name">%s</h3><span class="role">%s</span></div></div>'
            '<p data-i18n="agent.%s.desc">%s</p>'
            '<span class="agent-more" data-i18n="agents.view">查看提示词 →</span></div>'
            % (a["slug"], prefix, a["slug"], icons[a["phase"]], i, a["phase"], a["slug"],
               PHASE_LABEL["zh"][a["phase"]], a["slug"], a["name_zh"], a["slug"], a["slug"], a["desc_zh"]))
    return "\n        ".join(cards)


if __name__ == "__main__":
    import json, sys
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/docker-nvme/root/fenixd-website/.site-cache/fenixd/agents")
    ags = load_agents(d)
    print("agents:", len(ags))
    for a in ags:
        print("  %-24s %-10s %s / %s  (%d lines)" % (a["slug"], a["phase"], a["name_zh"], a["name_en"], a["lines"]))
