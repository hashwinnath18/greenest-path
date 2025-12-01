# Gemini Project Context: Greenest Path Bengaluru

This document provides a comprehensive overview of the "Greenest Path Bengaluru" project, designed to be used as a technical context for AI assistants.

## Project Overview

This is a Python-based geospatial analysis project that aims to find the most environmentally friendly ("greenest") routes between two points in Bengaluru, India.

The core idea is to calculate not just the shortest path, but also a "green" path that optimizes for better air quality and more vegetation. It achieves this by creating a weighted graph of the city's road network where the weight of each road segment is a function of its length, the local Air Quality Index (AQI), and the Normalized Difference Vegetation Index (NDVI).

The project is composed of two main parts:
1.  A **data processing pipeline** (`process_data.py`) that downloads, processes, and combines geographical and environmental data into a single, enriched road network graph.
2.  An **interactive web application** (`app/app.py`) built with Streamlit that allows a user to input two addresses, calculate both the shortest and "greenest" routes, and visualize them on a map with a side-by-side statistical comparison.

### Key Technologies
- **Python**: The core language for the project.
- **osmnx, geopandas, shapely**: For handling geospatial data and road networks.
- **pandas, numpy**: For data manipulation and numerical calculations.
- **rasterio, rasterstats**: For processing satellite (NDVI) raster data.
- **networkx**: For graph-based routing algorithms.
- **Streamlit**: For building the interactive web application.
- **folium, streamlit-folium**: For visualizing the routes on an interactive map.
- **requests**: For fetching AQI data from an external API.
- **scikit-learn**: As a dependency for spatial indexing in `osmnx`.

## Building and Running

Follow these steps to set up and run the project. All commands should be executed from the project's root directory.

### 1. Environment Setup

The project uses a Python virtual environment to manage dependencies.

```bash
# First, create the virtual environment (if it doesn't exist)
python3 -m venv venv

# Activate the environment
source venv/bin/activate
```

### 2. Install Dependencies

Install all required packages using the `requirements.txt` file.

```bash
python -m pip install -r requirements.txt
```

### 3. Data Processing

Run the data processing script to download and prepare the graph data. This step is only required once.

```bash
python process_data.py
```
This script creates the final enriched graph at `data/processed/roads_processed.graphml`.

### 4. Run the Web Application

Launch the Streamlit web application.

```bash
python -m streamlit run app/app.py
```
This will open the application in your web browser, where you can find and compare routes.

## Development Conventions

- **Project Structure**: The project is organized into distinct directories:
    - `app/`: Contains the Streamlit web application.
    - `data/`: Stores raw and processed data. The `process_data.py` script populates this directory.
    - `notebooks/`: Contains Jupyter notebooks for experimentation and analysis.
    - `src/`: Contains the core, reusable Python logic, organized into submodules like `routing`.
    - `venv/`: The Python virtual environment.

- **Dependency Management**: All Python dependencies are listed in `requirements.txt` and should be installed in a virtual environment.

- **Modularity**: Core logic is separated from the application and scripts. For example, the routing algorithms and cost functions are in the `src/routing/` submodule, making them reusable and easy to test.

- **Data Flow**: The intended data flow is for the `process_data.py` script to be the single source of truth for creating the final data artifact (`roads_processed.graphml`). The Streamlit application is a consumer of this artifact and does not perform its own data processing.

- **Code Style**: The code is generally well-documented with docstrings explaining the purpose of functions.
