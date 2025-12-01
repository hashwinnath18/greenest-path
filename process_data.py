
import os
import geopandas as gpd
import osmnx as ox
import networkx as nx
import rasterio
import numpy as np
import requests

# --- Configuration ---
DATA_DIR = "data"
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
RAW_DIR = os.path.join(DATA_DIR, "raw")
PLACE_NAME = "Bengaluru, India"

# Create directories if they don't exist
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

BOUNDARY_GEOJSON_PATH = os.path.join(RAW_DIR, "bengaluru_boundary.geojson")
ROADS_GRAPHML_PATH = os.path.join(PROCESSED_DIR, "roads_base.graphml")
NDVI_RASTER_PATH = os.path.join(RAW_DIR, "sentinel_ndvi", "ndvi_bengaluru_2024.tiff")
PROCESSED_GRAPHML_PATH = os.path.join(PROCESSED_DIR, "roads_processed.graphml")


# --- Main Functions ---

def download_boundary(place_name, file_path):
    """
    Downloads the boundary of a place and saves it as a GeoJSON file.
    """
    print(f"Fetching boundary for '{place_name}'...")
    if os.path.exists(file_path):
        print("Boundary file already exists. Skipping download.")
        return
        
    gdf = ox.geocode_to_gdf(place_name)
    gdf.to_file(file_path, driver='GeoJSON')
    print(f"Boundary saved to '{file_path}'")

def download_road_network(boundary_file, file_path):
    """
    Downloads the road network for a given boundary and saves it as a GraphML file.
    """
    print("Fetching road network...")
    if os.path.exists(file_path):
        print("Road network file already exists. Skipping download.")
        return

    boundary_gdf = gpd.read_file(boundary_file)
    polygon = boundary_gdf.geometry.iloc[0]
    
    graph = ox.graph_from_polygon(polygon, network_type='drive')
    
    ox.save_graphml(graph, file_path)
    print(f"Road network graph saved to '{file_path}'")

def process_ndvi(edges_gdf, ndvi_path):
    """
    Samples NDVI values for each road segment based on its centroid.
    """
    print("Processing NDVI data...")
    if not os.path.exists(ndvi_path):
        print(f"NDVI raster not found at '{ndvi_path}'. Skipping NDVI processing.")
        edges_gdf["ndvi"] = np.nan
        return edges_gdf

    with rasterio.open(ndvi_path) as raster:
        ndvi_data = raster.read(1)
        ndvi_transform = raster.transform
        ndvi_nodata = raster.nodata if raster.nodata is not None else -9999

    edges_gdf["centroid"] = edges_gdf.geometry.centroid

    def sample_ndvi(point):
        x, y = point.x, point.y
        try:
            col, row = ~ndvi_transform * (x, y)
            row, col = int(row), int(col)
            if 0 <= row < ndvi_data.shape[0] and 0 <= col < ndvi_data.shape[1]:
                val = ndvi_data[row, col]
                return float(val) if val != ndvi_nodata else np.nan
        except Exception:
            return np.nan
        return np.nan

    edges_gdf["ndvi"] = edges_gdf["centroid"].apply(sample_ndvi)
    print("NDVI processing complete.")
    return edges_gdf.drop(columns=["centroid"])

def process_aqi(edges_gdf):
    """
    Fetches AQI data and interpolates it for each road segment.
    """
    print("Processing AQI data...")
    
    edges_geo = edges_gdf.to_crs("EPSG:4326")
    centroids = edges_geo.geometry.centroid
    minx, miny, maxx, maxy = centroids.total_bounds

    # Create a grid for sampling AQI
    lats = np.linspace(miny, maxy, 29)
    lons = np.linspace(minx, maxx, 29)

    # Construct bulk API request
    lat_params = "&".join([f"latitude[]={lat}" for lat in lats])
    lon_params = "&".join([f"longitude[]={lon}" for lon in lons])
    url = f"https://air-quality-api.open-meteo.com/v1/air-quality?{lat_params}&{lon_params}&hourly=us_aqi"

    print("Fetching AQI data from Open-Meteo...")
    try:
        resp = requests.get(url, timeout=60).json()
        if not resp:
             raise ValueError("API response is empty")
    except Exception as e:
        print(f"Could not fetch or parse AQI data: {e}. Skipping AQI processing.")
        edges_gdf["aqi"] = np.nan
        return edges_gdf

    # Build AQI grid
    aqi_grid = np.zeros((len(lats), len(lons)))
    idx = 0
    for i in range(len(lats)):
        for j in range(len(lons)):
            try:
                aqi_grid[i, j] = resp[idx]["hourly"]["us_aqi"][0]
            except (IndexError, KeyError, TypeError):
                aqi_grid[i, j] = np.nan
            idx += 1
            
    # Interpolate AQI for each road
    def bilinear_interpolation(lat, lon):
        fx = (lon - minx) / (maxx - minx) * (len(lons) - 1) if maxx > minx else 0
        fy = (lat - miny) / (maxy - miny) * (len(lats) - 1) if maxy > miny else 0
        x0, y0 = int(fx), int(fy)
        x1, y1 = min(x0 + 1, len(lons)-1), min(y0 + 1, len(lats)-1)
        wx, wy = fx - x0, fy - y0

        v00 = aqi_grid[y0, x0]
        v10 = aqi_grid[y0, x1]
        v01 = aqi_grid[y1, x0]
        v11 = aqi_grid[y1, x1]
        
        # Handle nans in interpolation
        vals = [v for v in [v00, v10, v01, v11] if not np.isnan(v)]
        if not vals: return np.nan

        v00 = v00 if not np.isnan(v00) else np.mean(vals)
        v10 = v10 if not np.isnan(v10) else np.mean(vals)
        v01 = v01 if not np.isnan(v01) else np.mean(vals)
        v11 = v11 if not np.isnan(v11) else np.mean(vals)

        return (v00 * (1-wx)*(1-wy) + v10 * wx*(1-wy) + v01 * (1-wx)*wy + v11 * wx*wy)

    edges_gdf["aqi"] = [bilinear_interpolation(c.y, c.x) for c in centroids]
    print("AQI processing complete.")
    return edges_gdf


def main():
    """
    Main function to orchestrate the data processing pipeline.
    """
    print("--- Starting Data Processing ---")
    
    # Step 1: Download boundary
    download_boundary(PLACE_NAME, BOUNDARY_GEOJSON_PATH)
    
    # Step 2: Download road network
    download_road_network(BOUNDARY_GEOJSON_PATH, ROADS_GRAPHML_PATH)

    # Step 3: Load the base graph
    print("Loading base road network graph...")
    G = ox.load_graphml(ROADS_GRAPHML_PATH)

    # Step 4: Process environmental data
    edges_gdf = ox.graph_to_gdfs(G, nodes=False, edges=True)
    edges_gdf = edges_gdf.to_crs("EPSG:3857") # Project to a CRS with meters

    # Process NDVI and AQI
    edges_gdf = process_ndvi(edges_gdf, NDVI_RASTER_PATH)
    edges_gdf = process_aqi(edges_gdf)

    # Step 5: Update graph with new attributes
    print("Updating graph with environmental data...")
    for u_idx, v_idx, key_idx in edges_gdf.index:
        row_data = edges_gdf.loc[(u_idx, v_idx, key_idx)]
        
        # Ensure 'ndvi' and 'aqi' are present or default to NaN
        G.edges[u_idx, v_idx, key_idx].update({
            'ndvi': row_data.get('ndvi', np.nan),
            'aqi': row_data.get('aqi', np.nan)
        })

    # Step 6: Save the processed graph
    ox.save_graphml(G, PROCESSED_GRAPHML_PATH)
    print(f"--- Successfully created processed graph at '{PROCESSED_GRAPHML_PATH}' ---")

if __name__ == "__main__":
    main()
