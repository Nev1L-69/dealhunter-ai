from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Term = Annotated[str, Field(min_length=1, max_length=100)]
Money = Annotated[float, Field(ge=0, le=99999999, allow_inf_nan=False)]
Terms = Annotated[list[Term], Field(max_length=16)]


class Data(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Filters(Data):
    category: Term | None = None
    brand: Term | None = None
    model: Term | None = None
    keywords: Terms = []
    min_price: Money | None = None
    max_price: Money | None = None
    city: Term | None = None
    radius_km: int | None = Field(default=None, ge=0, le=1000)
    condition: Literal["new", "excellent", "good", "fair", "unknown"] | None = None
    required_features: Terms = []
    excluded_features: Terms = []
    delivery_available: bool | None = None
    source: Literal["demo", "import", "all", "willhaben"] = "all"

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("Invalid price range")
        if self.radius_km and not self.city:
            raise ValueError("Choose a city first")
        return self


class Search(Data):
    query: str = Field(default="", max_length=500)
    filters: Filters = Field(default_factory=Filters)
    limit: int = Field(default=40, ge=1, le=200)


class Save(Data):
    name: Term
    filters: Filters
    target: Money | None = None


class Preferences(Data):
    language: Literal["ru", "en", "de"] = "ru"
    telegram: bool = False
    alerts: bool = True
    city: Term = "Wien"
    ai: bool = False
