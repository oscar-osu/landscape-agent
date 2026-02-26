from typing import Annotated, Optional
from typing_extensions import TypedDict
from dataclasses import dataclass, field
from langgraph.graph.message import add_messages


@dataclass
class DesignRequirements:
    area: Optional[str] = None          # 面积（如：500平方米）
    style: Optional[str] = None         # 风格（如：中式、现代、日式）
    climate: Optional[str] = None       # 气候（如：温带、亚热带）
    budget: Optional[str] = None        # 预算（如：10万元）
    purpose: Optional[str] = None       # 用途（如：居家庭院、公共绿地）
    soil_type: Optional[str] = None     # 土壤类型（如：砂质壤土、黏土）

    def to_dict(self) -> dict:
        return {
            "area": self.area,
            "style": self.style,
            "climate": self.climate,
            "budget": self.budget,
            "purpose": self.purpose,
            "soil_type": self.soil_type,
        }

    def missing_fields(self) -> list[str]:
        fields_map = {
            "area": "面积",
            "style": "风格",
            "climate": "气候",
            "budget": "预算",
            "purpose": "用途",
            "soil_type": "土壤类型",
        }
        return [label for key, label in fields_map.items() if not getattr(self, key)]

    def is_complete(self) -> bool:
        return len(self.missing_fields()) == 0


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    requirements: DesignRequirements
    phase: str                              # collecting | generating | done
    requirements_complete: bool
    plant_recommendations: Optional[str]
    design_report: Optional[str]
    image_url: Optional[str]
    image_prompt: Optional[str]
    error_message: Optional[str]
