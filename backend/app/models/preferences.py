from pydantic import BaseModel, Field


class OptionItem(BaseModel):
    value: str
    label: str
    count: int | None = None


class RuntimeOption(BaseModel):
    value: int | None
    label: str


class PreferencesOptionsResponse(BaseModel):
    moods: list[OptionItem] = Field(default_factory=list)
    media_types: list[OptionItem] = Field(default_factory=list)
    watching_with: list[OptionItem] = Field(default_factory=list)
    languages: list[OptionItem] = Field(default_factory=list)
    runtime_options: list[RuntimeOption] = Field(default_factory=list)
    genres: list[OptionItem] = Field(default_factory=list)
    total_titles: int = 0
