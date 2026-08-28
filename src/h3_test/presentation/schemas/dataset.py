from h3 import is_valid_cell
from pydantic import BaseModel, Field, field_validator


class HexQuery(BaseModel):
    hex: str

    @field_validator("hex")
    def check_if_hex_is_valid(cls, value: str):
        if not is_valid_cell(value):
            raise ValueError("Invalid hex")
        return value


class AvgQuery(BaseModel):
    resolution: int = Field(ge=0, le=15)


class BboxQuery(BaseModel):
    border: list[tuple[float, float]]

    @field_validator("border", mode="before")
    def validate_border_string_to_points(cls, value):
        if isinstance(value, list) and len(value) == 1:
            value = value[0]

        if not isinstance(value, str):
            return value

        points = []
        for point in value.split(","):
            lat, long = map(float, point.split("/"))
            if not -90 <= lat <= 90:
                raise ValueError("Invalid latitude")
            if not -180 <= long <= 180:
                raise ValueError("Invalid longitude")
            points.append((lat, long))

        return points
