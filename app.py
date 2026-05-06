join(lines)


# =========================
# 数据结构
# =========================


@dataclass
class CampaignBrief:
    location: str
    goal: str
    audience: str
    channels: List[str]
    days: int
    style: str
    season_event: str
    local_assets: str
    budget_level: str
    constraints: str


@dataclass
class AgentRun:
    name: str
    role: str
    input_tokens_est: int
    output_tokens_est: int
    latency_sec: float
    output: Dict[str, Any]


@dataclass
class WorkflowRun:
    run_id: str
    created_at: str
    brief: CampaignBrief
    agent_runs: List[AgentRun]
    report_markdown: str

    @property
    def total_tokens_est(self) -> int:
        return sum(x.input_tokens_est + x.output_tokens_est for x in self.agent_runs)

    def result_map(self) -> Dict[str, Dict[str, Any]]:
        return {x.name: x.output for x in self.agent_runs}


# =========================
# LLM 客户端
# =========================


class LLMClient:
    def __init__(self, model: Optional[str] = None):
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.enabled = bool(self.api_key and OpenAI is not None)
        self.client = OpenAI(api_key=self.api_key) if self.enabled else None

    def json_call(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        if not self.enabled:
            raise RuntimeError("未配置 OPENAI_API_KEY，当前为 Demo 模式。")
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
        )
        text = resp.choices[0].message.content or ""
        return parse_json_safely(text)


# =========================
# Agent 基类
# =========================


class BaseAgent:
    name = "BaseAgent"
    role = "基础 Agent"

    def __init__(self, llm: LLMClient):
        self.llm = llm

    @property
    def system_prompt(self) -> str:
        return (
            "你是地方文旅多 Agent 自动化系统中的一个专业 Agent。"
            "请只输出合法 JSON，不要输出 Markdown 代码块，不要添加解释性前后缀。"
            "内容必须具体、真实、可落地，避免空泛口号。"
        )

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        raise NotImplementedError

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def run(self, brief: CampaignBrief, context: Dict[str, Any]) -> AgentRun:
        start = time.time()
        user_prompt = self.prompt(brief, context)
        input_tokens = estimate_tokens(self.system_prompt + user_prompt)
        try:
            output = self.llm.json_call(self.system_prompt, user_prompt) if self.llm.enabled else self.demo(brief, context)
        except Exception as exc:
            output = self.demo(brief, context)
            output["mode_note"] = f"模型调用不可用，已使用 Demo 模式：{exc}"
        latency = round(time.time() - start, 2)
        output_tokens = estimate_tokens(pretty(output))
        return AgentRun(self.name, self.role, input_tokens, output_tokens, latency, output)


# =========================
# 具体 Agent
# =========================


class PlannerAgent(BaseAgent):
    name = "PlannerAgent"
    role = "任务规划与 Agent 编排"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
请根据以下地方文旅运营需求，设计多 Agent 工作流。

需求：
{pretty(asdict(brief))}

输出 JSON 字段：
- project_summary: 一句话项目概述
- core_pain_points: 4 个核心痛点
- agent_architecture: 数组，每项包含 agent, responsibility, output
- workflow: 数组，每项包含 step, action, deliverable
- measurable_outcomes: 数组，说明效率、产出、Token 消耗价值
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "project_summary": f"为{brief.location}构建一套从文化洞察到内容发布的多 Agent 文旅运营自动化系统。",
            "core_pain_points": [
                "地方特色资料分散，人工整理和提炼成本高。",
                "文旅宣传常停留在口号层面，缺少连续内容运营。",
                "小红书、抖音、公众号等平台风格差异大，人工改写耗时。",
                "缺少发布前质检机制，容易出现事实不准、画面虚假或宣传夸张。",
            ],
            "agent_architecture": [
                {"agent": "CultureInsightAgent", "responsibility": "挖掘地方文化资产和传播定位", "output": "文化资产库与受众洞察"},
                {"agent": "StrategyAgent", "responsibility": "制定主题、口号、内容支柱和 KPI", "output": "运营策略"},
                {"agent": "CalendarAgent", "responsibility": "生成多平台内容日历", "output": "发布计划"},
                {"agent": "CopyAgent", "responsibility": "批量生成平台文案", "output": "图文/短视频/公众号文案"},
                {"agent": "VisualAgent", "responsibility": "生成 AI 海报与封面提示词", "output": "视觉提示词"},
                {"agent": "ReviewAgent", "responsibility": "质检、风险控制和优化建议", "output": "审校报告"},
            ],
            "workflow": [
                {"step": 1, "action": "理解项目目标与平台要求", "deliverable": "运营 brief"},
                {"step": 2, "action": "提取地方文化、风物、人物和场景", "deliverable": "文化洞察"},
                {"step": 3, "action": "形成主题传播策略", "deliverable": "主题口号与内容支柱"},
                {"step": 4, "action": "按天生成多平台发布内容", "deliverable": "内容日历"},
                {"step": 5, "action": "输出平台文案和视觉提示词", "deliverable": "可发布素材"},
                {"step": 6, "action": "检查事实、合规、风格一致性", "deliverable": "质检清单"},
            ],
            "measurable_outcomes": ["单次运行生成 20+ 条运营素材", "将人工策划时间压缩 60%-80%", "支持多轮 Agent 协作与长上下文传递", "复杂项目单次可消耗数十万 Token，适合申请更高额度"],
        }


class CultureInsightAgent(BaseAgent):
    name = "CultureInsightAgent"
    role = "地域文化洞察"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
请为地方文旅项目生成文化洞察。

需求：{pretty(asdict(brief))}
上游结果：{pretty(context.get('PlannerAgent', {}))}

输出 JSON 字段：
- positioning: 地方传播定位
- cultural_assets: 数组，每项包含 name, meaning, content_angle, visual_symbol
- audience_insights: 目标人群洞察
- differentiators: 差异化传播点
- facts_to_verify: 发布前需要核验的事实
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        assets = [x.strip() for x in re.split(r"[,，、\n]", brief.local_assets) if x.strip()] or ["老街", "市集", "田园", "地方美食"]
        return {
            "positioning": f"把{brief.location}塑造成兼具地方烟火气、自然慢生活和青年打卡体验的短途文旅目的地。",
            "cultural_assets": [
                {
                    "name": asset,
                    "meaning": "承载地方记忆和真实生活气质",
                    "content_angle": f"围绕{asset}讲述{brief.location}的日常美学、风物故事和旅行体验",
                    "visual_symbol": "自然光、真实人物、街巷纵深、细节特写",
                }
                for asset in assets[:8]
            ],
            "audience_insights": [
                f"{brief.audience}更容易被真实、可达、可拍、可收藏的内容吸引。",
                "短视频需要前三秒强钩子，图文内容需要路线感和收藏价值。",
                "地方文旅内容要避免过度包装，要让观众相信这里真的可以去。",
            ],
            "differentiators": ["真实地方生活", "低门槛短途出行", "风物与人物故事结合", "适合系列化视觉传播"],
            "facts_to_verify": ["景点/地点名称", "活动时间", "交通与停车信息", "产品价格", "历史典故来源"],
        }


class StrategyAgent(BaseAgent):
    name = "StrategyAgent"
    role = "运营策略生成"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
基于文化洞察生成运营策略。

需求：{pretty(asdict(brief))}
文化洞察：{pretty(context.get('CultureInsightAgent', {}))}

输出 JSON 字段：
- campaign_theme
- slogan
- core_message
- content_pillars: 4 个内容支柱，每项包含 pillar, description, example_topics
- channel_strategy: 每个平台策略，每项包含 channel, objective, style, frequency
- kpis: 每项包含 metric, target, reason
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "campaign_theme": f"走进{brief.location}：把日子过成风景",
            "slogan": f"在{brief.location}，遇见真实而发光的地方生活",
            "core_message": f"通过在地风物、真实人物、路线攻略和电影感视觉，让{brief.location}从普通地点转化为值得被看见、被体验、被分享的文旅目的地。",
            "content_pillars": [
                {"pillar": "在地风物", "description": "呈现地方农产、饮食、手作与四季物候。", "example_topics": ["一口吃到本地四季", "早市里的地方味道"]},
                {"pillar": "人文故事", "description": "通过本地居民、手艺人、返乡青年建立情感连接。", "example_topics": ["老街守艺人", "返乡青年的一天"]},
                {"pillar": "路线攻略", "description": "设计可直接执行的半日游、一日游、拍照路线。", "example_topics": ["周末半日游", "5 个电影感拍照点"]},
                {"pillar": "活动转化", "description": "结合市集、采摘季、节庆活动促进到访。", "example_topics": ["周末市集预告", "采摘季打卡指南"]},
            ],
            "channel_strategy": [
                {
                    "channel": ch,
                    "objective": "提升收藏与到访意愿" if ch in ["小红书", "公众号"] else "提升曝光、完播率与转发",
                    "style": "真实体验 + 高级视觉 + 清晰行动指引",
                    "frequency": "每周 3-5 条" if brief.days >= 7 else "活动期每日 1 条",
                }
                for ch in brief.channels
            ],
            "kpis": [
                {"metric": "素材产出", "target": f"不少于 {max(brief.days * len(brief.channels), 1)} 条", "reason": "形成连续内容矩阵"},
                {"metric": "收藏/转发", "target": "相较普通宣传内容提升 30%", "reason": "攻略型与清单型内容更易收藏"},
                {"metric": "风格一致性", "target": "90% 以上素材统一视觉基调", "reason": "增强地方品牌识别度"},
            ],
        }


class CalendarAgent(BaseAgent):
    name = "CalendarAgent"
    role = "多平台内容日历"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
请生成多平台内容日历，最多 30 条。

需求：{pretty(asdict(brief))}
策略：{pretty(context.get('StrategyAgent', {}))}

输出 JSON 字段：
- calendar: 数组，每项包含 day, channel, topic, format, hook, key_points, cta, visual_direction
- rhythm_note
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        topics = [
            "第一眼认识这座地方",
            "周末半日游路线",
            "早市与地方早餐",
            "本地风物和特色农产品",
            "适合拍照的电影感角落",
            "本地人的一天",
            "夜色与慢生活",
            "亲子/朋友出游攻略",
            "节庆活动预告",
            "游客体验合集",
        ]
        formats = {"小红书": "图文笔记", "抖音": "30-60 秒短视频", "公众号": "深度图文", "视频号": "短视频/直播预告", "微博": "话题短文"}
        rows = []
        total = min(30, max(1, brief.days) * max(1, len(brief.channels)))
        for i in range(total):
            day = i // len(brief.channels) + 1 if brief.channels else i + 1
            channel = brief.channels[i % len(brief.channels)] if brief.channels else "小红书"
            topic = f"{brief.location}{topics[i % len(topics)]}"
            rows.append({
                "day": f"第 {day} 天",
                "channel": channel,
                "topic": topic,
                "format": formats.get(channel, "图文/短视频"),
                "hook": f"很多人路过{brief.location}，却没真正看见它。",
                "key_points": ["真实场景", "本地人物", "可执行路线", "适合拍照分享"],
                "cta": "收藏这条路线，周末就出发" if channel != "公众号" else "留言推荐你记忆中的本地风景",
                "visual_direction": "电影感自然光、真实人物、宽阔构图、地方细节特写",
            })
        return {"calendar": rows, "rhythm_note": "先用强视觉建立认知，再用路线攻略降低到访门槛，最后用人物故事和活动信息促进转化。"}


class CopyAgent(BaseAgent):
    name = "CopyAgent"
    role = "平台文案生成"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        calendar = context.get("CalendarAgent", {}).get("calendar", [])[:12]
        return f"""
请根据内容日历生成平台文案。

需求：{pretty(asdict(brief))}
内容日历：{pretty(calendar)}

输出 JSON 字段：
- copies: 数组，每项包含 channel, title, opening, body, hashtags, cta, publish_note
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        copies = []
        for item in context.get("CalendarAgent", {}).get("calendar", [])[:12]:
            ch = item.get("channel", "小红书")
            topic = item.get("topic", brief.location)
            if ch == "抖音":
                body = f"前三秒：你以为{brief.location}只是地图上的一个名字？\n镜头一：清晨街巷与烟火气。\n镜头二：本地风物和真实笑脸。\n镜头三：一条周末就能出发的路线。\n结尾：把这里收藏进你的下一次短途旅行。"
                tags = [f"#{brief.location}", "#周末去哪儿", "#小城旅行", "#文旅推荐"]
            elif ch == "公众号":
                body = f"如果只用匆匆路过来认识{brief.location}，你可能会错过它真正动人的部分。这里的风景不只在景点里，也在清晨街巷、热闹市集和慢慢展开的日常生活中。本期整理一条适合轻松出发的路线，希望让更多人看见这份真实、温暖而有质感的地方之美。"
                tags = [brief.location, "地方文旅", "短途旅行"]
            else:
                body = f"来{brief.location}，不是为了赶景点，而是把一天慢下来。早一点出门，看街巷被阳光照亮；走进本地小店，听几句家常；再找一个有风的角落拍照。真正动人的风景，往往藏在普通生活里。"
                tags = [f"#{brief.location}旅行", "#周末短途游", "#宝藏小城", "#文旅打卡"]
            copies.append({
                "channel": ch,
                "title": f"{topic}：把普通日子拍成电影",
                "opening": item.get("hook", f"重新认识{brief.location}"),
                "body": body,
                "hashtags": tags,
                "cta": item.get("cta", "收藏起来，下一站就去"),
                "publish_note": "发布前补充真实地址、交通方式和活动时间。",
            })
        return {"copies": copies}


class VisualAgent(BaseAgent):
    name = "VisualAgent"
    role = "AI 视觉提示词生成"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        calendar = context.get("CalendarAgent", {}).get("calendar", [])[:12]
        return f"""
请为地方文旅内容生成 AI 图片/海报提示词。

需求：{pretty(asdict(brief))}
内容日历：{pretty(calendar)}

输出 JSON 字段：
- prompts: 数组，每项包含 topic, chinese_prompt, english_prompt, negative_prompt, poster_text
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        prompts = []
        for item in context.get("CalendarAgent", {}).get("calendar", [])[:12]:
            topic = item.get("topic", brief.location)
            prompts.append({
                "topic": topic,
                "chinese_prompt": f"中国地方文旅宣传海报，地点为{brief.location}，主题：{topic}。真实摄影风格，电影级构图，宽阔大气的空间层次，清晨或傍晚柔和自然光，真实游客与本地居民自然互动，街巷、田园、地方建筑或市集元素融合，色调高级温暖，细节清晰，国家地理纪实感与现代文旅海报质感结合，高分辨率。",
                "english_prompt": f"A realistic cinematic travel poster for {brief.location}, China, theme: {topic}. Grand composition, layered depth, soft natural morning or golden-hour light, authentic local streets, rural textures, market details, natural interaction between visitors and residents, premium documentary photography style, high-definition, elegant tourism campaign visual.",
                "negative_prompt": "low resolution, fake landmark, distorted people, random text, messy typography, over-saturated, cheap advertisement, cartoon style, unrealistic skyscrapers",
                "poster_text": f"{brief.location}｜把日子过成风景",
            })
        return {"prompts": prompts}


class ReviewAgent(BaseAgent):
    name = "ReviewAgent"
    role = "质量审校与风险控制"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
请审校当前文旅运营方案。

需求：{pretty(asdict(brief))}
全部结果：{pretty(context)}

输出 JSON 字段：
- score: 0-100
- strengths
- risks: 数组，每项包含 risk, level, suggestion
- revision_suggestions
- approval_checklist
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "score": 88,
            "strengths": ["流程完整，覆盖从洞察到发布的闭环", "多平台内容可以复用又能区分风格", "视觉提示词统一，适合批量出图"],
            "risks": [
                {"risk": "部分文化和活动信息需要当地核实", "level": "中", "suggestion": "发布前由当地负责人确认地名、历史、时间和价格"},
                {"risk": "画面过度电影化可能偏离真实", "level": "中", "suggestion": "保留真实街巷、自然光和普通人物，不要生成不存在的大型景点"},
                {"risk": "平台效果存在差异", "level": "低", "suggestion": "根据收藏率、完播率、转发率进行二次优化"},
            ],
            "revision_suggestions": ["补充真实交通方式和停车信息", "加入本地居民或游客真实评价", "为每条内容设置明确目标：收藏、预约、报名或到访"],
            "approval_checklist": ["地名是否准确", "活动时间是否可核验", "是否有绝对化宣传", "图片是否符合当地真实气质", "人物和素材授权是否清晰"],
        }


class ReportAgent(BaseAgent):
    name = "ReportAgent"
    role = "报告整合"

    def prompt(self, brief: CampaignBrief, context: Dict[str, Any]) -> str:
        return f"""
请把所有 Agent 输出整合成完整 Markdown 项目报告。

需求：{pretty(asdict(brief))}
全部结果：{pretty(context)}

输出 JSON 字段：
- report_markdown
"""

    def demo(self, brief: CampaignBrief, context: Dict[str, Any]) -> Dict[str, Any]:
        planner = context.get("PlannerAgent", {})
        strategy = context.get("StrategyAgent", {})
        calendar = context.get("CalendarAgent", {}).get("calendar", [])
        review = context.get("ReviewAgent", {})
        report = f"""# {brief.location} 多 Agent 文旅运营自动化系统 MVP 报告

生成时间：{now_text()}

## 1. 项目概述

本项目围绕 **{brief.location}** 构建多 Agent 协同运营自动化系统，目标是：**{brief.goal}**。
系统将原本分散的文化洞察、运营策略、内容日历、平台文案、AI 视觉提示词和质量审校整合成一条可运行的自动化流程。

主题：**{strategy.get('campaign_theme', '')}**  
口号：**{strategy.get('slogan', '')}**

## 2. 核心痛点

{chr(10).join('- ' + x for x in planner.get('core_pain_points', []))}

## 3. 多 Agent 架构

{chr(10).join(f"- **{x.get('agent')}**：{x.get('responsibility')}，输出：{x.get('output')}" for x in planner.get('agent_architecture', []))}

## 4. 运营策略

> {strategy.get('core_message', '')}

内容支柱：

{chr(10).join(f"- **{x.get('pillar')}**：{x.get('description')}" for x in strategy.get('content_pillars', []))}

## 5. 内容日历摘要

本轮共生成 **{len(calendar)}** 条内容，覆盖平台：**{', '.join(brief.channels)}**。

{md_table(calendar, ['day', 'channel', 'topic', 'format', 'hook', 'cta'], 10)}

## 6. 视觉方案

统一视觉方向：**{brief.style} + 真实地方生活 + 自然光 + 宽阔构图 + 高级文旅海报质感**。  
系统为每条内容生成中文提示词、英文提示词、负面提示词和海报文字，可用于 AI 海报、短视频封面和小红书首图生产。

## 7. 质检结果

综合评分：**{review.get('score', 0)} / 100**

优势：

{chr(10).join('- ' + x for x in review.get('strengths', []))}

发布前检查清单：

{chr(10).join('- ' + x for x in review.get('approval_checklist', []))}

## 8. Token Plan 说明

该系统不是单次问答，而是包含规划、洞察、策略、日历、文案、视觉、质检、报告八个环节。完整任务需要多轮上下文传递、批量生成和自动审校，Token 消耗明显高于普通聊天，但能换来更高的自动化程度和稳定产出。

## 9. 后续迭代

- 接入真实地方知识库，降低文化信息误差。
- 接入内容数据反馈，根据收藏率、完播率自动优化选题。
- 增加图片质量评分 Agent，自动筛选更高级的视觉方案。
- 支持批量城市/乡镇矩阵化运营。
"""
        return {"report_markdown": report}


# =========================
# 编排器
# =========================


class Orchestrator:
    def __init__(self, llm: LLMClient):
        self.agents = [
            PlannerAgent(llm),
            CultureInsightAgent(llm),
            StrategyAgent(llm),
            CalendarAgent(llm),
            CopyAgent(llm),
            VisualAgent(llm),
            ReviewAgent(llm),
            ReportAgent(llm),
        ]

    def run(self, brief: CampaignBrief, progress_cb=None) -> WorkflowRun:
        context: Dict[str, Any] = {}
        runs: List[AgentRun] = []
        run_id = uuid.uuid4().hex[:8]
        for idx, agent in enumerate(self.agents, start=1):
            if progress_cb:
                progress_cb(idx, len(self.agents), agent)
            run = agent.run(brief, context)
            runs.append(run)
            context[agent.name] = run.output
        report = context.get("ReportAgent", {}).get("report_markdown", "")
        workflow = WorkflowRun(run_id=run_id, created_at=now_text(), brief=brief, agent_runs=runs, report_markdown=report)
        save_run(workflow)
        return workflow


def workflow_to_dict(workflow: WorkflowRun) -> Dict[str, Any]:
    return {
        "run_id": workflow.run_id,
        "created_at": workflow.created_at,
        "brief": asdict(workflow.brief),
        "total_tokens_est": workflow.total_tokens_est,
        "agent_runs": [asdict(x) for x in workflow.agent_runs],
        "report_markdown": workflow.report_markdown,
    }


def save_run(workflow: WorkflowRun) -> None:
    run_dir = OUTPUT_DIR / workflow.run_id
    run_dir.mkdir(exist_ok=True)
    (run_dir / "full_result.json").write_text(pretty(workflow_to_dict(workflow)), encoding="utf-8")
    (run_dir / "report.md").write_text(workflow.report_markdown, encoding="utf-8")
    result_map = workflow.result_map()
    (run_dir / "content_calendar.csv").write_text(csv_from_rows(result_map.get("CalendarAgent", {}).get("calendar", [])), encoding="utf-8-sig")
    (run_dir / "platform_copies.csv").write_text(csv_from_rows(result_map.get("CopyAgent", {}).get("copies", [])), encoding="utf-8-sig")
    (run_dir / "visual_prompts.csv").write_text(csv_from_rows(result_map.get("VisualAgent", {}).get("prompts", [])), encoding="utf-8-sig")


# =========================
# Streamlit UI
# =========================


def render_sidebar() -> Tuple[List[str], str]:
    st.sidebar.header("运行设置")
    key_status = "✅ 已检测到 OPENAI_API_KEY，会尝试调用模型" if os.getenv("OPENAI_API_KEY") else "🟡 未配置 API Key，自动使用 Demo 模式"
    st.sidebar.info(key_status)
    model = st.sidebar.text_input("模型名称", value=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    channels = st.sidebar.multiselect("运营平台", ["小红书", "抖音", "公众号", "视频号", "微博"], default=["小红书", "抖音", "公众号"])
    return channels, model


def render_app() -> None:
    st.set_page_config(page_title=APP_NAME, page_icon="🧭", layout="wide")
    st.title("🧭 地方文旅多 Agent 协同运营自动化系统 MVP")
    st.caption("输入地点和目标，一键生成文化洞察、运营策略、内容日历、平台文案、视觉提示词和质检报告。")

    channels, model = render_sidebar()

    with st.form("brief"):
        col1, col2 = st.columns(2)
        with col1:
            location = st.text_input("地点 / 项目名称", "江苏扬州仪征马集")
            goal = st.text_area("运营目标", "提升地方文旅曝光，打造适合年轻人周末短途游的宣传内容")
            audience = st.text_input("目标人群", "18-35 岁年轻游客、大学生、亲子家庭、周边城市短途游客")
            season_event = st.text_input("季节 / 活动节点", "春夏周末、乡村市集、采摘季")
        with col2:
            days = st.slider("内容计划天数", 1, 14, 7)
            style = st.selectbox("视觉风格", ["高级电影感", "真实纪实风", "青春活力风", "国风诗意", "烟火气生活风"], index=0)
            budget_level = st.selectbox("预算水平", ["低预算", "中等预算", "较高预算"], index=1)
            local_assets = st.text_area("已有地方特色元素", "黑莓、茶叶、乡村街巷、田园风光、地方集市、慢生活")
            constraints = st.text_area("限制 / 注意事项", "不要夸大宣传，不要虚构不存在的景点，画面要真实高级，适合公开发布")
        submitted = st.form_submit_button("🚀 启动多 Agent 生成", use_container_width=True)

    if submitted:
        if not channels:
            st.error("请至少选择一个运营平台。")
            return
        brief = CampaignBrief(location, goal, audience, channels, days, style, season_event, local_assets, budget_level, constraints)
        llm = LLMClient(model=model)
        orch = Orchestrator(llm)
        progress = st.progress(0)
        status = st.empty()

        def cb(i: int, total: int, agent: BaseAgent) -> None:
            progress.progress((i - 1) / total)
            status.write(f"正在运行：{agent.name}｜{agent.role}")

        with st.spinner("多 Agent 正在协同工作..."):
            workflow = orch.run(brief, progress_cb=cb)
        progress.progress(1.0)
        status.success("生成完成。")
        st.session_state["workflow"] = workflow

    workflow: Optional[WorkflowRun] = st.session_state.get("workflow")
    if not workflow:
        st.warning("填写信息后点击生成。即使没有 API Key，也可以使用 Demo 模式完整运行。")
        return

    result_map = workflow.result_map()
    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("运行编号", workflow.run_id)
    c2.metric("Agent 数", len(workflow.agent_runs))
    c3.metric("Token 估算", f"{workflow.total_tokens_est:,}")
    c4.metric("生成时间", workflow.created_at.split(" ")[-1])

    tabs = st.tabs(["📌 总报告", "🧠 Agent 轨迹", "🏛️ 文化洞察", "📅 内容日历", "✍️ 平台文案", "🎨 视觉提示词", "✅ 质检", "📦 导出"])

    with tabs[0]:
        st.markdown(workflow.report_markdown)

    with tabs[1]:
        rows = [{"Agent": x.name, "角色": x.role, "输入Token估算": x.input_tokens_est, "输出Token估算": x.output_tokens_est, "耗时/s": x.latency_sec} for x in workflow.agent_runs]
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
        with st.expander("完整 JSON"):
            st.code(pretty(workflow_to_dict(workflow)), language="json")

    with tabs[2]:
        st.json(result_map.get("CultureInsightAgent", {}))

    with tabs[3]:
        calendar = result_map.get("CalendarAgent", {}).get("calendar", [])
        st.dataframe(pd.DataFrame(calendar), use_container_width=True)

    with tabs[4]:
        for i, item in enumerate(result_map.get("CopyAgent", {}).get("copies", []), start=1):
            with st.expander(f"{i}. [{item.get('channel')}] {item.get('title')}", expanded=i <= 2):
                st.write("**开头：**", item.get("opening", ""))
                st.write(item.get("body", ""))
                st.write("**标签：**", " ".join(item.get("hashtags", [])))
                st.write("**CTA：**", item.get("cta", ""))
                st.caption(item.get("publish_note", ""))

    with tabs[5]:
        for i, item in enumerate(result_map.get("VisualAgent", {}).get("prompts", []), start=1):
            with st.expander(f"{i}. {item.get('topic')}", expanded=i <= 2):
                st.write("**中文提示词**")
                st.code(item.get("chinese_prompt", ""), language="text")
                st.write("**英文提示词**")
                st.code(item.get("english_prompt", ""), language="text")
                st.write("**负面提示词**")
                st.code(item.get("negative_prompt", ""), language="text")
                st.write("**海报文字：**", item.get("poster_text", ""))

    with tabs[6]:
        st.json(result_map.get("ReviewAgent", {}))

    with tabs[7]:
        st.download_button("下载完整 JSON", pretty(workflow_to_dict(workflow)), f"full_result_{workflow.run_id}.json", "application/json", use_container_width=True)
        st.download_button("下载 Markdown 报告", workflow.report_markdown, f"report_{workflow.run_id}.md", "text/markdown", use_container_width=True)
        st.download_button("下载内容日历 CSV", csv_from_rows(result_map.get("CalendarAgent", {}).get("calendar", [])), f"content_calendar_{workflow.run_id}.csv", "text/csv", use_container_width=True)
        st.download_button("下载平台文案 CSV", csv_from_rows(result_map.get("CopyAgent", {}).get("copies", [])), f"platform_copies_{workflow.run_id}.csv", "text/csv", use_container_width=True)
        st.download_button("下载视觉提示词 CSV", csv_from_rows(result_map.get("VisualAgent", {}).get("prompts", [])), f"visual_prompts_{workflow.run_id}.csv", "text/csv", use_container_width=True)


if __name__ == "__main__":
    render_app()
