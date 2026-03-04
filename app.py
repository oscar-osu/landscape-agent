import os
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()

from agent.state import AgentState, DesignRequirements
from agent.graph import landscape_graph
from agent.prompts import CHAT_WELCOME_MESSAGE
from utils.validators import get_completion_status, REQUIRED_FIELDS

# ─── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="景观设计 AI 顾问",
    page_icon="🌿",
    layout="wide",
)

# ─── Password Gate ────────────────────────────────────────────────────────────

APP_PASSWORD = os.getenv("APP_PASSWORD", "landscape2026")

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🌿 景观设计 AI 顾问")
    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        st.subheader("请输入访问密码")
        pwd = st.text_input("密码", type="password", placeholder="请输入密码")
        if st.button("进入", use_container_width=True):
            if pwd == APP_PASSWORD:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("密码错误，请重试")
    st.stop()

# ─── Session State Init ───────────────────────────────────────────────────────

def init_session():
    if "agent_state" not in st.session_state:
        st.session_state.agent_state = AgentState(
            messages=[AIMessage(content=CHAT_WELCOME_MESSAGE)],
            requirements=DesignRequirements(),
            phase="collecting",
            requirements_complete=False,
            plant_recommendations=None,
            design_report=None,
            image_url=None,
            image_prompt=None,
            error_message=None,
        )
    if "generating" not in st.session_state:
        st.session_state.generating = False
    if "generation_done" not in st.session_state:
        st.session_state.generation_done = False


def reset_session():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


init_session()

# ─── Sidebar ──────────────────────────────────────────────────────────────────

FIELD_LABELS = {
    "area": "面积",
    "style": "风格",
    "climate": "气候",
    "budget": "预算",
    "purpose": "用途",
    "soil_type": "土壤类型",
}

with st.sidebar:
    st.title("🌿 景观设计 AI 顾问")
    st.divider()

    st.subheader("需求收集进度")
    req = st.session_state.agent_state.get("requirements") or DesignRequirements()
    status = get_completion_status(req)
    filled_count = sum(status.values())
    total_count = len(REQUIRED_FIELDS)

    st.progress(filled_count / total_count, text=f"{filled_count}/{total_count} 项已完成")

    for key, label in FIELD_LABELS.items():
        value = getattr(req, key)
        if value:
            st.success(f"✅ **{label}**: {value}")
        else:
            st.info(f"⬜ **{label}**: 待收集")

    st.divider()

    if st.button("🔄 新建对话", use_container_width=True):
        reset_session()

    st.divider()
    st.caption("由 Claude claude-sonnet-4-6 + DALL-E 3 提供支持")

# ─── Main Chat Area ───────────────────────────────────────────────────────────

st.title("景观设计方案生成")

# Display chat messages
chat_container = st.container()
with chat_container:
    messages = st.session_state.agent_state.get("messages", [])
    for msg in messages:
        if isinstance(msg, AIMessage):
            with st.chat_message("assistant", avatar="🌿"):
                st.markdown(msg.content)
        elif isinstance(msg, HumanMessage):
            with st.chat_message("user", avatar="👤"):
                st.markdown(msg.content)

# ─── Generation Progress Display ─────────────────────────────────────────────

phase = st.session_state.agent_state.get("phase", "collecting")

if phase == "generating" and st.session_state.generating:
    with st.status("正在生成景观设计方案...", expanded=True) as status_box:
        st.write("🌱 分析需求，生成植物推荐方案...")
        try:
            current_state = dict(st.session_state.agent_state)

            # Run plant_node manually to show incremental progress
            from agent.nodes import plant_node, report_node, image_prompt_node, image_gen_node

            plant_result = plant_node(current_state)
            current_state.update(plant_result)
            st.write("✅ 植物推荐方案完成")

            st.write("📝 生成景观设计报告（8个章节）...")
            report_result = report_node(current_state)
            current_state.update(report_result)
            st.write("✅ 设计报告完成")

            st.write("🎨 生成平面效果图...")
            prompt_result = image_prompt_node(current_state)
            current_state.update(prompt_result)
            image_result = image_gen_node(current_state)
            current_state.update(image_result)

            if current_state.get("image_url"):
                st.write("✅ 平面效果图生成完成")
            else:
                st.write(f"⚠️ 图片生成跳过: {current_state.get('error_message', '')}")

            # Add completion message to chat
            completion_msg = AIMessage(content="🎉 您的景观设计方案已生成完毕！请查看下方的详细内容。")
            current_state["messages"] = list(current_state.get("messages", [])) + [completion_msg]
            current_state["phase"] = "done"

            st.session_state.agent_state = current_state
            st.session_state.generating = False
            st.session_state.generation_done = True

            status_box.update(label="景观设计方案生成完成！", state="complete")
        except Exception as e:
            st.error(f"生成过程中出现错误：{str(e)}")
            st.session_state.generating = False
        st.rerun()

# ─── Results Tabs ─────────────────────────────────────────────────────────────

if st.session_state.generation_done or phase == "done":
    state = st.session_state.agent_state

    tab1, tab2, tab3 = st.tabs(["🌱 植物推荐", "📋 设计报告", "🖼️ 平面效果图"])

    with tab1:
        plants = state.get("plant_recommendations")
        if plants:
            st.markdown(plants)
        else:
            st.info("植物推荐尚未生成")

    with tab2:
        report = state.get("design_report")
        if report:
            st.markdown(report)
            st.download_button(
                label="📥 下载设计报告 (Markdown)",
                data=report,
                file_name="景观设计方案报告.md",
                mime="text/markdown",
                use_container_width=True,
            )
        else:
            st.info("设计报告尚未生成")

    with tab3:
        image_url = state.get("image_url")
        error_msg = state.get("error_message")
        image_prompt = state.get("image_prompt")

        if image_url:
            st.image(image_url, caption="AI 生成景观平面效果图", use_container_width=True)
            if image_prompt:
                with st.expander("查看图片生成提示词"):
                    st.code(image_prompt, language="text")
        elif error_msg:
            st.warning(f"图片生成提示：{error_msg}")
            if image_prompt:
                st.info("您可以使用以下提示词在 DALL-E 3 中手动生成：")
                st.code(image_prompt, language="text")
        else:
            st.info("平面效果图尚未生成")

# ─── Chat Input ───────────────────────────────────────────────────────────────

if phase in ("collecting", "generating") and not st.session_state.generating:
    user_input = st.chat_input("请输入您的回答...")

    if user_input:
        current_state = dict(st.session_state.agent_state)
        current_messages = list(current_state.get("messages", []))
        current_messages.append(HumanMessage(content=user_input))
        current_state["messages"] = current_messages

        # Run chat + extract + check cycle
        try:
            from agent.nodes import chat_node, extract_node, check_complete_node

            # 1. Extract requirements from updated conversation
            extract_result = extract_node(current_state)
            current_state.update(extract_result)

            # 2. Check completeness
            check_result = check_complete_node(current_state)
            current_state.update(check_result)

            if current_state.get("requirements_complete"):
                # All requirements collected — trigger generation
                st.session_state.generating = True
                current_state["phase"] = "generating"
                # Add a transitional AI message
                transition_msg = AIMessage(
                    content="太好了！您的所有需求信息已经收集完毕。正在为您生成专属景观设计方案，请稍候..."
                )
                current_state["messages"] = list(current_state.get("messages", [])) + [transition_msg]
            else:
                # Ask for next missing field
                chat_result = chat_node(current_state)
                current_state["messages"] = list(current_state.get("messages", [])) + chat_result["messages"]
                current_state["phase"] = "collecting"

            st.session_state.agent_state = current_state
        except Exception as e:
            st.error(f"处理输入时出现错误：{str(e)}")

        st.rerun()

elif phase == "done":
    st.chat_input('设计方案已生成，请点击"新建对话"开始新的设计', disabled=True)
