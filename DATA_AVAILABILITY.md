# Data Availability Statement

The study relies entirely on publicly available open-source geospatial datasets.
The specific data sources, variables, and repositories used for the multi-scale
habitat suitability modeling are structured below.

| Data theme | Variables / layers | Source |
|---|---|---|
| Topographic Data | Altitude, Slope, Aspect | USGS Shuttle Radar Topography Mission (SRTM) digital elevation model, available through [USGS EarthExplorer](https://earthexplorer.usgs.gov/) |
| Bioclimatic Data | Temperature | WorldClim 2.1 database, available at [WorldClim](https://www.worldclim.org/) |
| Vegetation Data | Canopy cover | ESRI Living Atlas of the World, available at [ArcGIS Living Atlas](https://livingatlas.arcgis.com/) |
| Land Cover Data | CORINE Land Cover classes | CORINE Land Cover 2018 (CLC 2018), Copernicus Land Monitoring Service, available at [Copernicus Land Monitoring Service](https://land.copernicus.eu/) |
| Infrastructure and Hydrological Data | Roads, city centers, fresh water sources | OpenStreetMap (OSM), available at [OpenStreetMap](https://www.openstreetmap.org/) |

## Source Details

Topographic layers including altitude, slope, and aspect were derived from the
USGS Shuttle Radar Topography Mission (SRTM) digital elevation model.

Temperature variables were obtained from the WorldClim 2.1 database.

Canopy cover was acquired from the ESRI Living Atlas of the World.

Land cover types were sourced from CORINE Land Cover 2018 (CLC 2018) via the
Copernicus Land Monitoring Service.

Vector layers used to derive distance to roads, distance to city centers, and
distance to fresh water sources were extracted and processed from OpenStreetMap
(OSM) data.
