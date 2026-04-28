from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


def add_title_slide(prs: Presentation, title: str, subtitle: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = subtitle


def add_bullets_slide(prs: Presentation, title: str, bullets: list[str]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    body = slide.shapes.placeholders[1].text_frame
    body.clear()
    for i, line in enumerate(bullets):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text = line
        p.level = 0
        p.font.size = Pt(22)


def main() -> None:
    prs = Presentation()

    add_title_slide(
        prs,
        "OA审批系统一期汇报",
        "项目状态汇报（老板版）\n日期：2026-03-30",
    )

    add_bullets_slide(
        prs,
        "一、项目目标",
        [
            "1个月内交付公司内部OA审批MVP（Web端）",
            "优先实现：可追溯、留痕、责任清晰",
            "先可用再优化，避免一次性做全量企微能力",
        ],
    )

    add_bullets_slide(
        prs,
        "二、一期范围（已完成）",
        [
            "审批中心四象限：我发起/待我审批/我已审批/抄送我的",
            "审批动作：同意、驳回、转交、加签、撤回",
            "抄送能力：cc_notify审计、cc_read已读回执",
            "通知能力：未读数接口+前端红点轮询",
            "审计能力：审计检索+管理员/员工权限边界",
        ],
    )

    add_bullets_slide(
        prs,
        "三、关键结果",
        [
            "后端自动化测试：42/42 通过",
            "前端生产构建：通过",
            "三内置模板：请假、报销、采购",
            "实施计划与验收文档已沉淀，具备试点基础",
        ],
    )

    add_bullets_slide(
        prs,
        "四、当前风险",
        [
            "浏览器端完整手工验收需按脚本补齐截图证据",
            "Windows环境测试需固定PYTHONPATH规范",
            "Pydantic存在弃用告警（短期不影响上线）",
        ],
    )

    add_bullets_slide(
        prs,
        "五、试点建议",
        [
            "先在1个部门灰度试点（建议行政/财务）",
            "周期建议：1周试运行+每日复盘",
            "重点观察：线上化覆盖率、审批时长、审计可用率",
        ],
    )

    add_bullets_slide(
        prs,
        "六、下阶段计划",
        [
            "补齐浏览器手工验收并形成签字版报告",
            "修复试点问题，输出V1.1稳定版",
            "再评估P1能力（复杂流程、体验优化、扩展协同）",
        ],
    )

    add_bullets_slide(
        prs,
        "七、管理结论",
        [
            "一期MVP已具备上线试点条件",
            "建议立刻进入“小范围试点+快速迭代”阶段",
            "目标是先稳住流程效率与可追溯，再做体验扩展",
        ],
    )

    out = Path("D:/project/oa_system/docs/superpowers/plans/2026-03-30-oa-mvp-boss-report.pptx")
    prs.save(out)
    print(str(out))


if __name__ == "__main__":
    main()
