"""
Vehicle Routing Problem (VRP) solver using Google OR-Tools.

Provides the RouteOptimizer class for solving VRP instances and a
create_mock_data() helper for generating test data.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Tuple

from ortools.constraint_solver import pywrapcp, routing_enums_pb2  # type: ignore[import-not-found]


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class RouteSolution:
    """Result returned by the optimizer for a single vehicle."""

    vehicle_id: int
    stops: List[int]
    distance: float


@dataclass
class OptimizationResult:
    """Aggregated result for the full VRP solution."""

    routes: List[RouteSolution]
    total_distance: float
    status: str  # "success" | "no_solution"


# ---------------------------------------------------------------------------
# RouteOptimizer
# ---------------------------------------------------------------------------

class RouteOptimizer:
    """Solve a Vehicle Routing Problem given a distance matrix.

    Parameters
    ----------
    distance_matrix : list[list[float]]
        2-D symmetric matrix of distances between locations.
    num_vehicles : int, optional
        Number of vehicles available (default ``1``).
    depot : int, optional
        Index of the depot location in the matrix (default ``0``).
    """

    def __init__(
        self,
        distance_matrix: List[List[float]],
        num_vehicles: int = 1,
        depot: int = 0,
    ) -> None:
        self.distance_matrix = distance_matrix
        self.num_vehicles = num_vehicles
        self.depot = depot

    # ---- internal helpers ------------------------------------------------

    def _create_data_model(self) -> dict:
        """Package data for OR-Tools."""
        return {
            "distance_matrix": self.distance_matrix,
            "num_vehicles": self.num_vehicles,
            "depot": self.depot,
        }

    @staticmethod
    def _extract_routes(
        manager: pywrapcp.RoutingIndexManager,
        routing: pywrapcp.RoutingModel,
        solution,
        num_vehicles: int,
    ) -> OptimizationResult:
        """Walk the solution and build RouteSolution objects."""

        routes: List[RouteSolution] = []
        total_distance = 0

        for vehicle_id in range(num_vehicles):
            index = routing.Start(vehicle_id)
            stops: List[int] = []
            route_distance = 0

            while not routing.IsEnd(index):
                node = manager.IndexToNode(index)
                stops.append(node)
                previous_index = index
                index = solution.Value(routing.NextVar(index))
                route_distance += routing.GetArcCostForVehicle(
                    previous_index, index, vehicle_id
                )

            # Append the depot to close the loop
            stops.append(manager.IndexToNode(index))
            route_distance = int(route_distance)
            total_distance += route_distance

            routes.append(
                RouteSolution(
                    vehicle_id=vehicle_id,
                    stops=stops,
                    distance=route_distance,
                )
            )

        return OptimizationResult(
            routes=routes,
            total_distance=total_distance,
            status="success",
        )

    # ---- public API ------------------------------------------------------

    def solve(self, time_limit_seconds: int = 30) -> OptimizationResult:
        """Run the VRP solver and return an ``OptimizationResult``.

        Parameters
        ----------
        time_limit_seconds : int, optional
            Maximum solver wall-clock time (default ``30``).

        Returns
        -------
        OptimizationResult
            Contains the ordered stops per vehicle and total distance.
        """

        data = self._create_data_model()
        num_locations = len(data["distance_matrix"])

        # Index manager & routing model
        manager = pywrapcp.RoutingIndexManager(
            num_locations,
            data["num_vehicles"],
            data["depot"],
        )
        routing = pywrapcp.RoutingModel(manager)

        # Distance callback
        def distance_callback(from_index: int, to_index: int) -> int:
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return int(data["distance_matrix"][from_node][to_node])

        transit_callback_index = routing.RegisterTransitCallback(
            distance_callback
        )
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

        # Dimension to track cumulative distance (optional but useful)
        dimension_name = "Distance"
        routing.AddDimension(
            transit_callback_index,
            0,       # no slack
            3_000_000,  # large upper bound
            True,    # start cumul to zero
            dimension_name,
        )
        distance_dimension = routing.GetDimensionOrDie(dimension_name)
        distance_dimension.SetGlobalSpanCostCoefficient(100)

        # Search parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.time_limit.seconds = time_limit_seconds

        # Solve
        solution = routing.SolveWithParameters(search_parameters)

        if solution is None:
            return OptimizationResult(
                routes=[],
                total_distance=0,
                status="no_solution",
            )

        return self._extract_routes(
            manager, routing, solution, data["num_vehicles"]
        )


# ---------------------------------------------------------------------------
# Mock data helper
# ---------------------------------------------------------------------------

def _haversine(
    coord1: Tuple[float, float],
    coord2: Tuple[float, float],
) -> float:
    """Return the Haversine distance (in metres) between two (lat, lon) pairs."""
    R = 6_371_000  # Earth radius in metres

    lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
    lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def create_mock_data(
    num_stops: int = 10,
    seed: int | None = 42,
) -> dict:
    """Generate mock depot + delivery-stop coordinates and a distance matrix.

    Parameters
    ----------
    num_stops : int
        Total number of locations including the depot (default ``10``).
    seed : int | None
        Random seed for reproducibility.

    Returns
    -------
    dict
        ``coordinates`` – list of ``(lat, lon)`` tuples (index 0 is the depot).
        ``distance_matrix`` – 2-D list of integer distances in metres.
        ``depot`` – always ``0``.
    """

    rng = random.Random(seed)

    # Centre the cluster around a realistic point (Hyderabad, India)
    base_lat, base_lon = 17.385, 78.4867

    coordinates: List[Tuple[float, float]] = []
    for _ in range(num_stops):
        lat = base_lat + rng.uniform(-0.05, 0.05)
        lon = base_lon + rng.uniform(-0.05, 0.05)
        coordinates.append((round(lat, 6), round(lon, 6)))  # type: ignore[call-overload]

    # Build a symmetric distance matrix (integers, in metres)
    distance_matrix: List[List[int]] = []
    for i in range(num_stops):
        row: List[int] = []
        for j in range(num_stops):
            if i == j:
                row.append(0)
            else:
                row.append(int(_haversine(coordinates[i], coordinates[j])))  # type: ignore[arg-type]
        distance_matrix.append(row)

    return {
        "coordinates": coordinates,
        "distance_matrix": distance_matrix,
        "depot": 0,
    }


# ---------------------------------------------------------------------------
# Quick CLI smoke test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    data = create_mock_data()
    print("Coordinates (depot + 9 stops):")
    for idx, coord in enumerate(data["coordinates"]):
        label = "DEPOT" if idx == 0 else f"Stop {idx}"
        print(f"  {label}: {coord}")

    optimizer = RouteOptimizer(
        distance_matrix=data["distance_matrix"],
        num_vehicles=1,
        depot=data["depot"],
    )
    result = optimizer.solve(time_limit_seconds=5)

    print(f"\nStatus: {result.status}")
    for route in result.routes:
        print(f"Vehicle {route.vehicle_id}: {route.stops}  "
              f"(distance: {route.distance} m)")
    print(f"Total distance: {result.total_distance} m")
