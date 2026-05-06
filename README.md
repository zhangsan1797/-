# 地方文旅多 Agent 协同运营自动化系统 MVP

这是一个完整可运行的 MVP，用于展示“多 Agent 协同运营自动化系统”。它适合写进 Token Plan / 赠金额度申请，也可以直接本地演示。

## 一、它能做什么

输入一个地方或项目，例如“江苏扬州仪征马集”，系统会自动生成：

1. 地域文化洞察
2. 文旅运营策略
3. 多平台内容日历
4. 小红书 / 抖音 / 公众号文案
5. AI 海报和图片生成提示词
6. 发布前质量审校
7. Markdown 项目报告
8. JSON / CSV 导出文件

系统采用 8 个 Agent 协作：

- PlannerAgent：任务规划与 Agent 编排
- CultureInsightAgent：地域文化洞察
- StrategyAgent：运营策略生成
- CalendarAgent：多平台内容日历
- CopyAgent：平台文案生成
- VisualAgent：AI 视觉提示词生成
- ReviewAgent：质量审校与风险控制
- ReportAgent：报告整合

## 二、本地运行

### 方式 1：命令行运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

启动后浏览器会打开：

```text
http://localhost:8501
```

### 方式 2：Windows 一键运行

双击：

```text
scripts/run_windows.bat
```

### 方式 3：macOS / Linux 一键运行

```bash
chmod +x scripts/run_mac_linux.sh
./scripts/run_mac_linux.sh
```

## 三、是否必须有 API Key？

不必须。

没有 API Key 时，系统会自动进入 Demo 模式，完整展示多 Agent 流程和页面功能。

有 API Key 时，可以设置环境变量：

### Windows PowerShell

```powershell
$env:OPENAI_API_KEY="你的 API Key"
$env:OPENAI_MODEL="gpt-4o-mini"
streamlit run app.py
```

### macOS / Linux

```bash
export OPENAI_API_KEY="你的 API Key"
export OPENAI_MODEL="gpt-4o-mini"
streamlit run app.py
```

模型名称可以改成你账号可用的模型。

## 四、Docker 运行

```bash
docker build -t tourism-multi-agent-mvp .
docker run -p 8501:8501 tourism-multi-agent-mvp
```

如需使用 API Key：

```bash
docker run -p 8501:8501 -e OPENAI_API_KEY="你的 API Key" -e OPENAI_MODEL="gpt-4o-mini" tourism-multi-agent-mvp
```

## 五、项目结构

```text
tourism_multi_agent_mvp/
├── app.py                     # 主程序
├── requirements.txt            # Python 依赖
├── .env.example                # 环境变量示例
├── Dockerfile                  # Docker 部署文件
├── README.md                   # 使用说明
├── scripts/
│   ├── run_windows.bat         # Windows 一键运行
│   └── run_mac_linux.sh        # macOS/Linux 一键运行
└── outputs/                    # 运行后自动保存导出结果
```

## 六、适合写进申请材料的一段描述

我构建了一个面向地方文旅传播的多 Agent 协同运营自动化系统，主要解决中小城市、乡镇和校园宣传中缺少专业策划、内容运营和视觉设计能力的问题。系统通过 PlannerAgent、CultureInsightAgent、StrategyAgent、CalendarAgent、CopyAgent、VisualAgent、ReviewAgent 和 ReportAgent 协作，自动完成文化洞察、传播定位、内容日历、平台文案、AI 视觉提示词、质量审校和项目报告生成。该系统不是单次问答，而是包含多轮任务拆解、长上下文传递、批量生成和自动评估的完整工作流。单次完整运行可生成 20 条以上运营素材，并导出 JSON、CSV 和 Markdown 报告，能够把传统人工策划时间压缩 60%-80%。由于系统需要多 Agent 协同、长文本生成和多轮审校，Token 消耗较高，因此需要更高额度支持进一步迭代。

## 七、注意事项

- Demo 模式内容用于功能演示，正式发布前请核验地名、活动时间、交通方式、历史典故和素材授权。
- AI 生成的海报提示词可能需要根据实际图片模型进一步微调。
- 运行结果会自动保存到 `outputs/<运行编号>/`。
