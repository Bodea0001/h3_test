from typing import NamedTuple
from statistics import median
from collections.abc import Generator, Iterable

import h3
from simplekml import Kml
from shapely.geometry import Polygon, shape, mapping

import exceptions as app_exc


class LevelAggregationKey(NamedTuple):
    index: str
    cell_id: int


class H3Dataset:
    def __init__(self, latitude: float, longitude: float, radius: int, resolution: int):
        self._latitude = latitude
        self._longitude = longitude
        self._radius = radius
        self._resolution = resolution

        indexes = get_h3_indexes_in_radius(latitude, longitude, radius, resolution)
        self._data = calculate_data(indexes)
        self._avg = self._calculate_avg()
        self._bbox_limit = self._make_dataset_limit()

    def hex(self, index: str) -> list[tuple[str, int, int]]:
        self._check_if_index_is_valid(index)

        child_indexes = self._get_child_indexes(index)
        return self.get_data_by_indexes(child_indexes)

    def avg(self, resolution: int) -> list[tuple[str, int, int]]:
        if resolution not in self._avg:
            raise app_exc.InvalidH3Resolution(
                resolution,
                minimum=0,
                maximum=self._resolution,
            )

        return self._avg[resolution]

    def bbox(self, points: list[tuple[float, float]]) -> list[tuple[str, int, int]]:
        bbox_indexes = self._get_bbox_indexes(points)
        return self.get_data_by_indexes(bbox_indexes)

    def bbox_kml(self, points: list[tuple[float, float]]) -> str:
        bbox_indexes = self._get_bbox_indexes(points)
        kml = Kml()

        for index in bbox_indexes:
            boundary = [(long, lat) for lat, long in h3.cell_to_boundary(index)]
            boundary.append(boundary[0])
            kml.newpolygon(name=index, outerboundaryis=boundary)

        return kml.kml(format=False)

    def get_data_by_indexes(self, indexes: Iterable[str]) -> list[tuple[str, int, int]]:
        return [
            (index, self._data[index][0], self._data[index][1])
            for index in indexes
            if index in self._data
        ]

    def _calculate_avg(self) -> dict[int, list[tuple[str, int, int]]]:
        result = {}

        for resolution in range(self._resolution):
            resolution_data: dict[LevelAggregationKey, list[int]] = {}

            for index in self._data:
                child_level, child_cell_id = self._data[index]
                parent_index = h3.cell_to_parent(index, resolution)

                key = LevelAggregationKey(parent_index, child_cell_id)
                if key not in resolution_data:
                    resolution_data[key] = []

                resolution_data[key].append(child_level)

            result[resolution] = [
                (key.index, int(median(levels)), key.cell_id)
                for key, levels in resolution_data.items()
            ]

        result[self._resolution] = [
            (index, values[0], values[1]) for index, values in self._data.items()
        ]

        return result

    def _get_bbox_indexes(self, points: list[tuple[float, float]]) -> set[str]:
        border = self._make_border(points)
        limited_border = border.intersection(self._bbox_limit)
        if limited_border.is_empty:
            return set()

        limited_border_geo = mapping(limited_border)
        h3_shape = h3.geo_to_h3shape(limited_border_geo)

        border_indexes = set(
            h3.h3shape_to_cells_experimental(h3_shape, self._resolution, contain="full")
        )
        valid_indexes = border_indexes & self._data.keys()
        return valid_indexes

    @staticmethod
    def _check_if_index_is_valid(index: str) -> None:
        if not h3.is_valid_cell(index):
            raise app_exc.InvalidH3CellIndex(index)

    @staticmethod
    def _make_border(points: list[tuple[float, float]]) -> Polygon:
        if len(points) < 3:
            raise app_exc.InvalidBorder

        normalized_points = points[:-1] if points[0] == points[-1] else points

        if len(normalized_points) != len(set(normalized_points)):
            raise app_exc.InvalidBorder

        for lat, long in normalized_points:
            if not -90 <= lat <= 90:
                raise app_exc.InvalidBorder

            if not -180 <= long <= 180:
                raise app_exc.InvalidBorder

        polygon = Polygon([(long, lat) for lat, long in normalized_points])

        if polygon.is_empty or not polygon.is_valid or polygon.area == 0:
            raise app_exc.InvalidBorder

        return polygon

    def _get_child_indexes(self, parent_index: str) -> set[str]:
        parent_resolution = h3.get_resolution(parent_index)

        if parent_resolution > self._resolution:
            raise app_exc.InvalidH3Resolution(
                parent_resolution,
                minimum=0,
                maximum=self._resolution,
            )
        if parent_resolution == self._resolution:
            return {parent_index}

        child_indexes = {
            index
            for index in self._data
            if h3.cell_to_parent(index, parent_resolution) == parent_index
        }

        return child_indexes

    def _make_dataset_limit(self):
        indexes = set(self._data.keys())

        for index in self._data:
            indexes.update(h3.grid_disk(index, 1))

        h3_shape = h3.cells_to_h3shape(indexes)
        shapely_shape = shape(h3.h3shape_to_geo(h3_shape))

        return shapely_shape.convex_hull


def get_h3_indexes_in_radius(
    latitude: float, longitude: float, radius: int, resolution: int
) -> Generator[str]:
    center_h3_index = h3.latlng_to_cell(latitude, longitude, resolution)

    avg_edge_len = h3.average_hexagon_edge_length(resolution)
    steps = int(radius // avg_edge_len)

    indexes = h3.grid_disk(center_h3_index, steps)
    valid_indexes = _get_valid_h3_indexes(indexes, latitude, longitude, radius)

    return valid_indexes


def calculate_data(indexes: Iterable[str]) -> dict[str, tuple[int, int]]:
    data = {index: (calculate_level(index), calculate_cell(index)) for index in indexes}
    return data


def calculate_level(index: str) -> int:
    return (h3.str_to_int(index) // 512) % 74 - 120


def calculate_cell(index: str) -> int:
    return (h3.str_to_int(index) // 512) % 100 + 1


def _get_valid_h3_indexes(
    indexes: list[str], lat: float, long: float, radius: int
) -> Generator[str]:
    valid_indexes = (
        index
        for index in indexes
        if h3.great_circle_distance((lat, long), h3.cell_to_latlng(index)) < radius
    )
    return valid_indexes
