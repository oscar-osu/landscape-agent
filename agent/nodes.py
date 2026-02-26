import json
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from agent.state import AgentState, DesignRequirements
from agent.prompts import (
    CHAT_SYSTEM_PROMPT,
    EXTRACT_SYSTEM_PROMPT,
    EXTRACT_USER_PROMPT,
    PLANT_SYSTEM_PROMPT,
    REPORT_SYSTEM_PROMPT,
    IMAGE_PROMPT_SYSTEM,
)
from utils.validators import is_requirements_complete, get_missing_fields
from utils.image_gen import generate_landscape_image


def _get_llm(temperature: float = 0.7) -> ChatOpenAI:
    return ChatOpenAI(
        model="deepseek-chat",
        temperature=temperature,
        openai_api_key=os.getenv("DEEPSEEK_API_KEY"),
        openai_api_base="https://api.deepseek.com",
    )


def _format_collected_info(req: DesignRequirements) -> str:
    labels = {
        "area": "面积",
        "style": "风格",
        "climate": "气候",
        "budget": "预算",
        "purpose": "用途",
        "soil_type": "土壤类型",
    }
    lines = []
    for key, label in labels.items():
        value = getattr(req, key)
        if value:
            lines.append(f"- {label}: {value}")
    return "\n".join(lines) if lines else "（尚未收集任何信息）"


def _format_conversation_history(messages: list) -> str:
    lines = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            lines.append(f"用户: {msg.content}")
        elif isinstance(msg, AIMessage):
            lines.append(f"助手: {msg.content}")
    return "\n".join(lines)


# ─── Node 1: chat_node ───────────────────────────────────────────────────────

def chat_node(state: AgentState) -> dict:
    """Guide conversation to collect missing requirement fields."""
    req = state.get("requirements") or DesignRequirements()
    missing = get_missing_fields(req)
    collected = _format_collected_info(req)

    system_content = CHAT_SYSTEM_PROMPT.format(
        collected_info=collected,
        missing_fields="、".join(missing) if missing else "（全部已收集）",
    )

    llm = _get_llm(temperature=0.7)
    messages = state.get("messages", [])

    response = llm.invoke([SystemMessage(content=system_content)] + messages)

    return {
        "messages": [response],
        "phase": "collecting",
    }


# ─── Node 2: extract_node ─────────────────────────────────────────────────────

def extract_node(state: AgentState) -> dict:
    """Extract structured requirements from conversation history."""
    messages = state.get("messages", [])
    existing_req = state.get("requirements") or DesignRequirements()

    conversation_history = _format_conversation_history(messages)
    existing_dict = existing_req.to_dict()
    existing_str = json.dumps(existing_dict, ensure_ascii=False, indent=2)

    user_prompt = EXTRACT_USER_PROMPT.format(
        conversation_history=conversation_history,
        existing_requirements=existing_str,
    )

    llm = _get_llm(temperature=0)
    response = llm.invoke([
        SystemMessage(content=EXTRACT_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])

    try:
        # Strip markdown code blocks if present
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        extracted = json.loads(content.strip())
    except (json.JSONDecodeError, IndexError):
        extracted = {}

    # Merge extracted with existing (don't overwrite non-null with null)
    new_req = DesignRequirements(
        area=extracted.get("area") or existing_req.area,
        style=extracted.get("style") or existing_req.style,
        climate=extracted.get("climate") or existing_req.climate,
        budget=extracted.get("budget") or existing_req.budget,
        purpose=extracted.get("purpose") or existing_req.purpose,
        soil_type=extracted.get("soil_type") or existing_req.soil_type,
    )

    return {"requirements": new_req}


# ─── Node 3: check_complete_node ─────────────────────────────────────────────

def check_complete_node(state: AgentState) -> dict:
    """Check if all 6 required fields are collected."""
    req = state.get("requirements") or DesignRequirements()
    complete = is_requirements_complete(req)

    return {
        "requirements_complete": complete,
        "phase": "generating" if complete else "collecting",
    }


# ─── Node 4: plant_node ───────────────────────────────────────────────────────

def plant_node(state: AgentState) -> dict:
    """Generate plant recommendations as a Markdown table."""
    req = state["requirements"]

    system_content = PLANT_SYSTEM_PROMPT.format(
        area=req.area,
        style=req.style,
        climate=req.climate,
        budget=req.budget,
        purpose=req.purpose,
        soil_type=req.soil_type,
    )

    llm = _get_llm(temperature=0.7)
    response = llm.invoke([SystemMessage(content=system_content)])

    return {"plant_recommendations": response.content}


# ─── Node 5: report_node ──────────────────────────────────────────────────────

def report_node(state: AgentState) -> dict:
    """Generate a complete 8-section landscape design report."""
    req = state["requirements"]
    plants = state.get("plant_recommendations", "")

    system_content = REPORT_SYSTEM_PROMPT.format(
        area=req.area,
        style=req.style,
        climate=req.climate,
        budget=req.budget,
        purpose=req.purpose,
        soil_type=req.soil_type,
        plant_recommendations=plants,
    )

    llm = _get_llm(temperature=0.7)
    response = llm.invoke([SystemMessage(content=system_content)])

    return {"design_report": response.content}


# ─── Node 6: image_prompt_node ───────────────────────────────────────────────

def image_prompt_node(state: AgentState) -> dict:
    """Translate Chinese requirements into a DALL-E 3 English prompt."""
    req = state["requirements"]

    system_content = IMAGE_PROMPT_SYSTEM.format(
        area=req.area,
        style=req.style,
        climate=req.climate,
        budget=req.budget,
        purpose=req.purpose,
        soil_type=req.soil_type,
    )

    llm = _get_llm(temperature=0.7)
    response = llm.invoke([SystemMessage(content=system_content)])

    return {"image_prompt": response.content.strip()}


# ─── Node 7: image_gen_node ───────────────────────────────────────────────────

def image_gen_node(state: AgentState) -> dict:
    """Call DALL-E 3 API to generate the landscape floor plan image."""
    prompt = state.get("image_prompt", "")
    if not prompt:
        return {"error_message": "图片提示词为空，跳过图片生成", "phase": "done"}

    image_url, error = generate_landscape_image(prompt)

    if error:
        return {"error_message": error, "phase": "done"}

    return {"image_url": image_url, "phase": "done", "error_message": None}
