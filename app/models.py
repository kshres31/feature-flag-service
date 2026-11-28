from pydantic import BaseModel, Field


class Rule(BaseModel):
    """Turns the flag on for users whose `attribute` is one of `values`."""

    attribute: str
    values: list[str]


class FlagIn(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    description: str = ""
    enabled: bool = False
    rollout: int = Field(0, ge=0, le=100)
    rules: list[Rule] = []


class FlagUpdate(BaseModel):
    description: str | None = None
    enabled: bool | None = None
    rollout: int | None = Field(None, ge=0, le=100)
    rules: list[Rule] | None = None


class EvalRequest(BaseModel):
    user: dict = {}
