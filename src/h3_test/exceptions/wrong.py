from exceptions.base import BaseAppException


class Wrongness(BaseAppException):
    pass


class InvalidBorder(Wrongness):
    def __init__(self) -> None:
        super().__init__("Border must be a valid geographic polygon")


class InvalidH3CellIndex(Wrongness):
    def __init__(self, index: str) -> None:
        self.index = index
        super().__init__(f"Invalid H3 cell index: {index}")


class InvalidH3Resolution(Wrongness):
    def __init__(self, resolution: int, *, minimum: int, maximum: int) -> None:
        self.resolution = resolution
        self.minimum = minimum
        self.maximum = maximum
        super().__init__(f"H3 resolution must be between {minimum} and {maximum}")
