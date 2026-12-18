from pydantic import BaseModel, Field


class ImageAsset(BaseModel):
    path: str
    url: str
    sizes: dict[str, str] = Field(default_factory=dict)
