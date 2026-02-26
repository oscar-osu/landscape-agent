from agent.state import DesignRequirements

REQUIRED_FIELDS = {
    "area": "面积",
    "style": "风格",
    "climate": "气候",
    "budget": "预算",
    "purpose": "用途",
    "soil_type": "土壤类型",
}


def get_completion_status(req: DesignRequirements) -> dict[str, bool]:
    """Return a dict mapping field names to whether they are filled."""
    return {key: bool(getattr(req, key)) for key in REQUIRED_FIELDS}


def get_missing_fields(req: DesignRequirements) -> list[str]:
    """Return list of Chinese labels for unfilled fields."""
    return [label for key, label in REQUIRED_FIELDS.items() if not getattr(req, key)]


def is_requirements_complete(req: DesignRequirements) -> bool:
    """Return True if all 6 required fields are filled."""
    return all(bool(getattr(req, key)) for key in REQUIRED_FIELDS)


def get_next_missing_field_key(req: DesignRequirements) -> str | None:
    """Return the key of the first unfilled field, or None if all complete."""
    for key in REQUIRED_FIELDS:
        if not getattr(req, key):
            return key
    return None
