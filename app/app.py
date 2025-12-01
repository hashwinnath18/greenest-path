import sys
import os
import streamlit as st
import folium
from streamlit_folium import folium_static
import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd
import numpy as np
import re

# Add the project root to the Python path to allow imports from 'src'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.routing.routing import find_route, get_route_geodataframe
from src.routing.cost_functions import combined_cost

# --- 1. SETUP AND DATA LOADING ---
st.set_page_config(page_title="Green Navigator", layout="wide")
st.title("Green Navigator: Bengaluru")
st.markdown("Find the shortest or the 'greenest' route in Bengaluru. The greenest route considers air quality (AQI) and vegetation (NDVI) to find a healthier path.")

# Cache data loading to improve performance
# @st.cache_data
# def load_data():
#     """
#     Loads the processed road network graph with all environmental data.
#     """
#     graph_path = "data/processed/roads_processed.graphml"
#     if not os.path.exists(graph_path):
#         st.error(f"Processed graph not found at '{graph_path}'. Please run the `process_data.py` script first.")
#         return None
    
#     # Load the processed graph with all attributes
#     G = ox.load_graphml(graph_path)
#     return G

@st.cache_data
def load_data():
    """
    Loads the processed road network graph with all environmental data.
    """
    graph_path = "data/processed/roads_processed.graphml"
    if not os.path.exists(graph_path):
        st.error(f"Processed graph not found at '{graph_path}'. Please run the `process_data.py` script first.")
        return None
    
    # Load the processed graph with all attributes
    G = ox.load_graphml(graph_path)
    
    # Convert string attributes back to floats
    for u, v, key, data in G.edges(keys=True, data=True):
        if 'ndvi' in data:
            try:
                data['ndvi'] = float(data['ndvi']) if data['ndvi'] not in ['nan', None, ''] else np.nan
            except (ValueError, TypeError):
                data['ndvi'] = np.nan
        
        if 'aqi' in data:
            try:
                data['aqi'] = float(data['aqi']) if data['aqi'] not in ['nan', None, ''] else np.nan
            except (ValueError, TypeError):
                data['aqi'] = np.nan
    
    return G

G = load_data()

# --- 2. USER INPUT ---
st.sidebar.header("Route Finder")
start_address = st.sidebar.text_input("Start Address", "Jayanagar, Bengaluru")
end_address = st.sidebar.text_input("End Address", "Hebbal, Bengaluru")

route_preference = st.sidebar.slider(
    "Greenness Preference (0=Shortest, 1=Greenest)", 
    0.0, 1.0, 0.5, 0.1,
    help="Adjust the slider to prioritize a shorter path or a 'greener' path with better air quality and more vegetation."
)
ndvi_weight = route_preference
aqi_weight = 1.0 - route_preference

if st.sidebar.button("Find Routes"):
    if G is None:
        st.stop()

    try:
        # --- 3. GEOCODING AND ROUTE CALCULATION ---
        with st.spinner("Geocoding addresses and calculating routes..."):
            # Geocode addresses to lat/lon points
            start_point = ox.geocode(start_address)
            end_point = ox.geocode(end_address)
            
            # Find the shortest route
            shortest_route = find_route(G, start_point, end_point, weight_function='length')
            
            # Find the greenest route
            greenest_route = find_route(G, start_point, end_point, weight_function=lambda u, v, d: combined_cost(u, v, d, ndvi_weight=ndvi_weight, aqi_weight=aqi_weight))

        if shortest_route is None or greenest_route is None:
            st.error("Could not find a route. Please check the addresses or try different locations.")
        else:
            # --- 4. VISUALIZATION ---
            start_lat, start_lon = start_point
            end_lat, end_lon = end_point

            # Convert routes to GeoDataFrames for analysis and plotting
            shortest_gdf = get_route_geodataframe(G, shortest_route)
            greenest_gdf = get_route_geodataframe(G, greenest_route)

            # Create a Folium map centered on the start point
            m = folium.Map(location=[start_lat, start_lon], zoom_start=12)

            # Add routes to the map
            folium.GeoJson(shortest_gdf, name="Shortest Route", style_function=lambda x: {'color': 'red', 'weight': 4, 'opacity': 0.8}).add_to(m)
            folium.GeoJson(greenest_gdf, name="Greenest Route", style_function=lambda x: {'color': 'green', 'weight': 5, 'opacity': 0.8}).add_to(m)

            # Add markers for start and end points
            folium.Marker([start_lat, start_lon], popup=f"Start: {start_address}", icon=folium.Icon(color="blue", icon="play")).add_to(m)
            folium.Marker([end_lat, end_lon], popup=f"End: {end_address}", icon=folium.Icon(color="purple", icon="stop")).add_to(m)

            folium.LayerControl().add_to(m)
            
            # Display the map
            st.subheader("Route Map")
            folium_static(m, width=1000, height=600)

            # --- 5. ROUTE COMPARISON ---
            st.subheader("Route Comparison")
            
            # Calculate stats
            shortest_dist = shortest_gdf['length'].sum() / 1000
            greenest_dist = greenest_gdf['length'].sum() / 1000
            
            # Use weighted average for environmental stats
            shortest_ndvi = np.average(shortest_gdf['ndvi'], weights=shortest_gdf['length'])
            greenest_ndvi = np.average(greenest_gdf['ndvi'], weights=greenest_gdf['length'])
            
            shortest_aqi = np.average(shortest_gdf['aqi'], weights=shortest_gdf['length'])
            greenest_aqi = np.average(greenest_gdf['aqi'], weights=greenest_gdf['length'])

            # Display stats in columns
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("##### Shortest Route")
                st.metric("Distance", f"{shortest_dist:.2f} km")
                # st.metric("Avg. NDVI", f"{shortest_ndvi:.3f}")
                # st.metric("Avg. AQI", f"{shortest_aqi:.2f}")

            with col2:
                st.markdown("##### Greenest Route")
                st.metric("Distance", f"{greenest_dist:.2f} km")
                # st.metric("Avg. NDVI", f"{greenest_ndvi:.3f}")
                # st.metric("Avg. AQI", f"{greenest_aqi:.2f}")

    except Exception as e:
        st.error(f"An error occurred: {e}. This might be due to an invalid address or a network issue.")
