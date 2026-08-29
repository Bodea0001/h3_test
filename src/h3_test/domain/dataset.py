from math import floor
from statistics import median
from collections.abc import Generator, Iterable

import h3
import h3.api.basic_int as h3_int
from simplekml import Kml
from shapely.geometry import Polygon, shape, mapping

import exceptions as app_exc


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
            boundary = [(long, lat) for lat, long in h3_int.cell_to_boundary(index)]
            boundary.append(boundary[0])
            kml.newpolygon(name=index, outerboundaryis=boundary)

        return kml.kml(format=False)

    def get_data_by_indexes(self, indexes: Iterable[int]) -> list[tuple[str, int, int]]:
        return [self._data[index] for index in indexes if index in self._data]

    def _calculate_avg(self) -> dict[int, list[tuple[str, int, int]]]:
        result = {self._resolution: list(self._data.values())}

        child_group: dict[int, dict[int, list[int]]] = {}
        for index, (index_str, level, cell_id) in self._data.items():
            child_group[index] = {cell_id: [level]}

        resolution = self._resolution - 1
        while resolution >= 0:
            result[resolution] = []
            parent_group: dict[int, dict[int, list[int]]] = {}

            for child_index, cells in child_group.items():
                parent_index: int = h3_int.cell_to_parent(child_index, resolution)

                if parent_index not in parent_group:
                    parent_group[parent_index] = {}

                for cell_id, levels in cells.items():
                    if cell_id not in parent_group[parent_index]:
                        parent_group[parent_index][cell_id] = []
                    parent_group[parent_index][cell_id].extend(levels)

            for index, cells in parent_group.items():
                index_str = h3.int_to_str(index)

                for cell_id, levels in cells.items():
                    result[resolution].append((index_str, floor(median(levels)), cell_id))

            child_group = parent_group
            resolution -= 1

        return result

    def _get_bbox_indexes(self, points: list[tuple[float, float]]) -> set[int]:
        border = self._make_border(points)
        limited_border = border.intersection(self._bbox_limit)
        if limited_border.is_empty:
            return set()

        limited_border_geo = mapping(limited_border)
        h3_shape = h3_int.geo_to_h3shape(limited_border_geo)

        border_indexes = set(
            h3_int.h3shape_to_cells_experimental(h3_shape, self._resolution, contain="full")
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

    def _get_child_indexes(self, parent_index: str) -> set[int]:
        parent_index_int = h3.str_to_int(parent_index)
        parent_resolution = h3_int.get_resolution(parent_index_int)

        if parent_resolution > self._resolution:
            raise app_exc.InvalidH3Resolution(
                parent_resolution,
                minimum=0,
                maximum=self._resolution,
            )
        if parent_resolution == self._resolution:
            return {parent_index_int}

        child_indexes = {
            index
            for index in self._data
            if h3_int.cell_to_parent(index, parent_resolution) == parent_index_int
        }

        return child_indexes

    def _make_dataset_limit(self):
        indexes = set(self._data.keys())

        for index in self._data:
            indexes.update(h3_int.grid_disk(index, 1))

        h3_shape = h3_int.cells_to_h3shape(indexes)
        shapely_shape = shape(h3_int.h3shape_to_geo(h3_shape))

        return shapely_shape.convex_hull


def get_h3_indexes_in_radius(
    latitude: float, longitude: float, radius: int, resolution: int
) -> Generator[int]:
    center_h3_index = h3_int.latlng_to_cell(latitude, longitude, resolution)

    avg_edge_len = h3_int.average_hexagon_edge_length(resolution)
    steps = int(radius // avg_edge_len)

    indexes = h3_int.grid_disk(center_h3_index, steps)
    valid_indexes = _get_valid_h3_indexes(indexes, latitude, longitude, radius)

    return valid_indexes


def calculate_data(indexes: Iterable[int]) -> dict[int, tuple[str, int, int]]:
    data = {
        index: (h3.int_to_str(index), calculate_level(index), calculate_cell(index))
        for index in indexes
    }
    return data


def calculate_level(index: int) -> int:
    return (index // 512) % 74 - 120


def calculate_cell(index: int) -> int:
    return (index // 512) % 100 + 1


def _get_valid_h3_indexes(
    indexes: list[int], lat: float, long: float, radius: int
) -> Generator[int]:
    valid_indexes = (
        index
        for index in indexes
        if h3_int.great_circle_distance((lat, long), h3_int.cell_to_latlng(index)) < radius
    )
    return valid_indexes
