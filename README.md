# DeepSeek Interview Agent

一个面向求职和实习面试准备的 AI Agent 项目。用户输入目标公司、岗位 JD、简历或项目经历后，系统会生成结构化中文面试准备报告，覆盖岗位匹配、项目深挖、八股预测、行为面问题、复习计划和模拟面试脚本。

## 核心能力

- FastAPI 后端接口和 WebSocket 长任务通信
- 前端页面输入公司、JD、简历和准备目标
- PDF / 图片材料解析与 OCR 文本抽取
- 候选人长期 memory 保存与轻量 RAG 召回
- 公开资料检索与上下文压缩
- 中文结构化 Prompt 约束报告输出
- DeepSeek 模型生成 Markdown 面试准备报告
- Markdown、PDF、Word 多格式导出
- 基于已有报告的继续追问

## 执行流程

用户在前端提交目标公司、岗位 JD 和个人经历后，系统先将输入整理成统一的 `task`。如果包含 PDF 或图片，后端会先解析成文本。随后前端通过 WebSocket 发送 `start` 请求，FastAPI 后端解析参数并进入报告生成流程。

候选人资料会被保存到 `data/candidate_profile.md`，再按 Markdown 标题和段落切成 chunk。系统对当前任务和每个 chunk 做关键词 tokenize，通过 token overlap 计算相关性，并召回 Top-K 相关经历拼回任务上下文。之后系统结合公开资料检索结果构造中文结构化 Prompt，调用 DeepSeek 生成报告，最后导出为 Markdown、PDF 和 Word 文件。

## 快速启动

Windows 下可以直接双击：

```text
一键启动Agent.bat
```

或在 PowerShell 中运行：

```powershell
.\start_agent.ps1
```

脚本会自动检查虚拟环境、安装依赖、寻找可用端口并启动服务。

## 环境变量

请基于 `.env.example` 创建本地 `.env` 文件，并填入自己的模型和检索服务配置。

```powershell
Copy-Item .env.example .env
```

注意：`.env` 已加入 `.gitignore`，不要把 API Key 提交到仓库。

## 目录说明

- `backend/`：FastAPI 服务、WebSocket 任务调度、报告生成和导出逻辑
- `backend/interview_assistant/`：面试助手相关模块，包括 OCR、候选人 memory、Prompt 和来源质量处理
- `frontend/`：前端页面、交互脚本和样式
- `gpt_researcher/`：底层研究、检索、上下文压缩和 LLM 调用相关能力
- `outputs/`：本地生成的报告输出目录，默认不提交
- `data/`：本地候选人资料目录，默认不提交私人资料

## 提交前检查

仓库已忽略以下本地文件和目录：

- `.env`
- `.venv/`
- `outputs/`
- `logs/`
- `my-docs/`
- `data/candidate_profile.md`
- `*.log`

提交到 GitHub 前请确认没有把个人简历、API Key、生成报告或日志文件加入 Git。
