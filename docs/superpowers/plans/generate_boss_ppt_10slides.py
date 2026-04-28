"""生成老板汇报用 10 页详版 PPTX（里程碑、KPI 占位、预算占位）。"""
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt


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
        p.font.size = Pt(20)


def main() -> None:
    prs = Presentation()

    # 1/10 封面
    add_title_slide(
        prs,
        "OA 审批系统一期建设汇报（详版）",
        "目标 · 范围 · 里程碑 · KPI · 预算 · 风险 · 下阶段\n日期：2026-03-30",
    )

    # 2/10 背景与目标
    add_bullets_slide(
        prs,
        "1. 背景与项目目标",
        [
            "背景：审批线下流转多、过程难追溯、责任边界不清",
            "一期目标：1 个月内交付 Web 端审批 MVP，优先可追溯与留痕",
            "策略：先跑通高频流程与审计闭环，再对标企微做体验扩展",
            "组织：当前为 Faker 种子模拟用户，试点后可对接真实组织",
        ],
    )

    # 3/10 一期范围
    add_bullets_slide(
        prs,
        "2. 一期范围（已实现能力）",
        [
            "审批中心：我发起 / 待我审批 / 我已审批 / 抄送我的",
            "动作：同意、驳回（意见必填）、转交、加签、发起人撤回",
            "抄送：抄送通知审计、抄送已读回执",
            "通知：未读数接口 + 顶栏红点轮询",
            "审计：审计日志查询 + 管理员/员工权限边界",
            "模板：内置 请假、报销、采购 三套流程",
        ],
    )

    # 4/10 技术架构
    add_bullets_slide(
        prs,
        "3. 技术架构与交付物",
        [
            "前端：Vue 3 + Vite，生产构建已通过",
            "后端：FastAPI + SQLAlchemy，JWT 鉴权",
            "文档：PRD、设计 spec、实施计划、验收证据、手工 UAT 脚本",
            "质量：后端自动化测试 42 项通过（需配置 PYTHONPATH）",
            "说明：写操作带 Idempotency-Key，降低重复提交风险",
        ],
    )

    # 5/10 里程碑
    add_bullets_slide(
        prs,
        "4. 一期里程碑（四周节奏）",
        [
            "第 1 周：冻结状态机、审计字段、三模板初版；骨架可提交待办",
            "第 2 周：四象限列表、详情时间轴、同意/驳回主链路",
            "第 3 周：撤回、抄送已读、审计检索、通知、幂等与错误体",
            "第 4 周：手工验收、试点灰度、问题快修与复盘",
            "当前：研发主线已完成，进入「手工验收签字 + 试点」阶段",
        ],
    )

    # 6/10 当前进度
    add_bullets_slide(
        prs,
        "5. 当前进度与质量结果",
        [
            "后端：pytest 全量 42 passed",
            "前端：npm run build 通过",
            "契约：认证 refresh/logout、审计列表、模板三件套已对齐",
            "待补：按《浏览器手工验收脚本》完成截图与签字记录",
        ],
    )

    # 7/10 KPI 占位
    add_bullets_slide(
        prs,
        "6. 试点 KPI 建议（请财务/业务填写目标值）",
        [
            "审批线上化覆盖率：目标 ____%（试点部门内）",
            "平均审批时长：基线 ____ 小时 → 目标 ____ 小时",
            "审计查询可用率：抽检 ____ 单，完整率目标 ≥ 99%",
            "用户满意度（试点问卷）：目标 ____ 分（5 分制）",
            "故障响应：P1 级 ____ 小时内恢复",
        ],
    )

    # 8/10 预算占位
    add_bullets_slide(
        prs,
        "7. 预算与资源（占位，请财务/HR 核定）",
        [
            "已发生：研发人力 ____ 人月 × 单价 ____ = ____ 元（如适用）",
            "试点支持：培训/驻场 ____ 人天 × ____ 元 = ____ 元",
            "基础设施：服务器/域名/证书 年约 ____ 元（如自建）",
            "后续 P1：预计追加 ____ 人月，用于体验与复杂流程",
            "备注：以上为模板占位，正式立项请替换为实际数字",
        ],
    )

    # 9/10 风险
    add_bullets_slide(
        prs,
        "8. 风险与应对",
        [
            "风险：手工验收未闭环 → 应对：1 周内按脚本完成并归档",
            "风险：Windows/CI 测试 PYTHONPATH 不一致 → 应对：pytest.ini 或文档固化",
            "风险：试点范围膨胀 → 应对：锁定三模板，新需求进 P1 评审",
            "风险：技术债（Pydantic 弃用）→ 应对：排期小版本统一升级",
        ],
    )

    # 10/10 下阶段与决策
    add_bullets_slide(
        prs,
        "9. 下阶段与决策请求",
        [
            "建议决策 1：批准 1 个部门试点（建议行政或财务）",
            "建议决策 2：明确试点周期（建议 1 周）与复盘节奏",
            "建议决策 3：确认 KPI 目标值与预算口径后写入正式立项",
            "下阶段：V1.1 稳定版 → P1（复杂流程、附件、统计报表等）",
            "结论：一期 MVP 具备试点条件，建议进入灰度与数据验证",
        ],
    )

    out = Path("D:/project/oa_system/docs/superpowers/plans/2026-03-30-oa-mvp-boss-report-10slides.pptx")
    prs.save(out)
    print(str(out))


if __name__ == "__main__":
    main()
