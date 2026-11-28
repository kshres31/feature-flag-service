from pydantic import BaseModel, Field


class FlagIn(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    description: str = ""
    enabled: bool = False
    rollout: int = Field(0, ge=0, le=100)


class FlagUpdate(BaseModel):
    description: str | None = None
    enabled: bool | None = None
    rollout: int | None = Field(None, ge=0, le=100)


class EvalRequest(BaseModel):
    user: dict = {}
