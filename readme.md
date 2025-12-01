# Greenest Path Bengaluru

This project is a geospatial analysis tool to find the most environmentally friendly ("greenest") routes for travel within Bengaluru, India. It calculates routes by considering not only the shortest path but also environmental factors like Air Quality Index (AQI) and vegetation levels (NDVI).

## Project Status

This project is currently under development. The immediate next steps involve streamlining the data processing pipeline and building a user interface to interact with the routing engine.

## Setup Instructions

Follow these steps to set up your local development environment.

### 1. Create a Virtual Environment

It is highly recommended to use a Python virtual environment to manage project dependencies.
Run these commands in CMD

```bash
# Create the virtual environment
python -m venv venv

# Activate the environment
.\venv\Scripts\activate.bat
```

### 2. Install Dependencies

Install all the required Python packages using the `requirements.txt` file.

```bash
# Install all dependencies
pip install -r requirements.txt
```

### 3. Google Earth Engine (Optional)

This project uses the Google Earth Engine Python API (`earthengine-api`) for fetching satellite imagery (NDVI data). If you wish to refresh or use new data, you must first authenticate your environment.

```bash
# Authenticate and initialize the Earth Engine API
earthengine authenticate
```

## How to Run

### 1. Process Data

Before running the application, you need to build the processed graph file that contains the road network and all environmental data.

Run the `process_data.py` script from the root of the project:

```bash
python process_data.py
```

This script will:
1.  Download the boundary for Bengaluru.
2.  Download the road network from OpenStreetMap.
3.  Fetch and process Air Quality Index (AQI) data.
4.  Process the local vegetation (NDVI) raster data.
5.  Combine all data into a single graph file located at `data/processed/roads_processed.graphml`.

This step only needs to be run once.

### 2. Run the Web Application

Once the data is processed, you can launch the web application using Streamlit.

```bash
streamlit run app/app.py
```

This will open a new tab in your web browser with the Green Navigator application. You can then enter start and end addresses to find the shortest and greenest routes.

## Next Steps

1.  **Data Processing**: A script will be created to automate the download and processing of all necessary data (boundaries, road networks, AQI, NDVI).
2.  **Application**: A user interface (CLI or web app) will be built to allow users to input start and end locations and visualize the greenest route.
