
import numpy as np

def green_cost(length, ndvi, aqi, ndvi_weight=0.7, aqi_weight=0.3):
    """
    Calculates a 'green' cost for a road segment, prioritizing high NDVI (more green)
    and low AQI (better air).

    Args:
        length (float): The physical length of the road segment.
        ndvi (float): Normalized Difference Vegetation Index, scaled 0-1.
        aqi (float): Air Quality Index.
        ndvi_weight (float): How much to prioritize NDVI (0 to 1).
        aqi_weight (float): How much to prioritize AQI (0 to 1).

    Returns:
        float: The calculated 'green' cost.
    """
    # Normalize NDVI: Higher is better, so we invert it for cost.
    # We expect NDVI to be between -1 and 1, but for simplicity let's assume it's scaled 0-1.
    # A small epsilon is added to avoid division by zero if ndvi is 0.
    ndvi_cost = 1 / (ndvi + 1e-6)

    # Normalize AQI: Higher is worse, so it directly contributes to cost.
    # AQI values can vary, so we might need a more sophisticated normalization,
    # but for now, a linear scale is fine.
    aqi_cost = aqi

    # Combine costs
    environmental_cost = (ndvi_cost * ndvi_weight) + (aqi_cost * aqi_weight)

    # The final cost is the length penalized by the environmental factors.
    # This means longer roads are naturally more costly, and this is amplified
    # by poor environmental conditions.
    return length * (1 + environmental_cost)

def combined_cost(u, v, edge_data, ndvi_weight=0.7, aqi_weight=0.3):
    """
    A cost function for use with networkx algorithms that combines length,
    NDVI, and AQI.
    """
    length = edge_data.get("length", 1)

    try:
        # OSMnx can store length as a list/tuple if an edge combines multiple OSM ways.
        if isinstance(length, (list, tuple)):
            length = sum(length)
        
        # Ensure the final length is a numeric type before using it.
        length = float(length)

    except Exception as e:
        # If conversion fails, raise a specific error to help with debugging.
        raise TypeError(
            f"Failed to process edge length. Original value: '{length}' "
            f"(type: {type(length)}). Error: {e}"
        )

    ndvi = edge_data.get("ndvi", 0.5)  # Default to a neutral value if missing
    aqi = edge_data.get("aqi", 50)      # Default to a moderate AQI if missing

    # Handle potential NaN values from data processing
    if np.isnan(ndvi):
        ndvi = 0.5
    if np.isnan(aqi):
        aqi = 50

    return green_cost(length, ndvi, aqi, ndvi_weight, aqi_weight)
