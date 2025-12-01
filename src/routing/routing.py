
import osmnx as ox
import networkx as nx
from shapely.geometry import Point
from .cost_functions import combined_cost

def find_route(G, start_point, end_point, weight_function):
    """
    Finds the shortest path between two points on a graph using a custom
    weight function.

    Args:
        G (networkx.MultiDiGraph): The graph to search.
        start_point (tuple): A (latitude, longitude) tuple for the start point.
        end_point (tuple): A (latitude, longitude) tuple for the end point.
        weight_function (callable or string): The weight function to use for routing.
                                            Can be a string (like 'length') or a
                                            callable (like combined_cost).

    Returns:
        list: A list of node IDs representing the route, or None if no route is found.
    """
    # Find the nearest nodes in the graph to the start and end points
    start_node = ox.nearest_nodes(G, start_point[1], start_point[0])
    end_node = ox.nearest_nodes(G, end_point[1], end_point[0])

    try:
        # Calculate the shortest path using the specified weight function
        if callable(weight_function):
            route = nx.shortest_path(G, start_node, end_node, weight=weight_function)
        else:
            # If it's a string like 'length', networkx handles it directly.
            route = nx.shortest_path(G, start_node, end_node, weight=weight_function)
        return route
    except nx.NetworkXNoPath:
        # Handle cases where no path exists between the start and end nodes
        return None

def get_route_geodataframe(G, route):
    """
    Converts a route (a list of nodes) into a GeoDataFrame of road segments.

    Args:
        G (networkx.MultiDiGraph): The graph the route belongs to.
        route (list): A list of node IDs.

    Returns:
        geopandas.GeoDataFrame: A GeoDataFrame containing the road segments of the route.
    """
    # Create a GeoDataFrame from the route
    route_gdf = ox.routing.route_to_gdf(G, route)
    return route_gdf
