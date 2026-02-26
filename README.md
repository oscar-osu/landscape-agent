# 景观设计 AI Agent

基于 **DeepSeek + DALL-E 3** 的景观设计方案自动生成工具。通过多轮对话收集需求，自动输出植物推荐、设计报告和平面效果图。

## 功能

- 多轮对话收集 6 项设计需求（面积、风格、气候、预算、用途、土壤类型）
- 自动生成植物推荐清单
- 自动生成专业景观设计报告
- DALL-E 3 生成平面效果图

## 技术栈

- **DeepSeek** — 对话、信息提取、报告生成
- **DALL-E 3** — 平面效果图生成
- **LangGraph** — Agent 工作流编排
- **Streamlit** — Web 界面

## 快速开始

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd landscape-agent
```

### 2. 安装依赖

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API key：

```
DEEPSEEK_API_KEY=your_deepseek_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
```

- DeepSeek API key：[platform.deepseek.com](https://platform.deepseek.com)
- OpenAI API key（用于 DALL-E 3）：[platform.openai.com](https://platform.openai.com)

### 4. 启动

```bash
streamlit run app.py
```

浏览器访问 http://localhost:8501

## 使用流程

1. 在对话框中回答关于景观设计的问题
2. 系统自动收集 6 个必要字段
3. 信息完整后自动依次生成：植物推荐 → 设计报告 → 平面效果图
