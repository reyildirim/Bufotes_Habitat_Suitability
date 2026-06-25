from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent

# Input file geodatabase. Keep the real .gdb out of GitHub if it is large or licensed.
INPUT_GDB = PROJECT_DIR / "Bufotes.gdb"

# All outputs are written here so source data and old runs do not get mixed.
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_GDB_NAME = "Bufotes_Suitability.gdb"

# Layer names as they appear in Bufotes.gdb.
LAYERS = {
    "elevation": "Elevation",
    "slope": "Slope",
    "aspect": "Aspect",
    "canopy": "Canopy",
    "temperature": "Temperature",
    "land_cover": "Land Cover",
    "road_network": "Road Network",
    "waterways": "Waterways",
    "district_center": "District Center",
    "validation_points": "Bufotes_Viridis",
}

# Field used when converting Land Cover polygons/features to raster.
# Change this to the real categorical/numeric field in Bufotes.gdb.
LAND_COVER_VALUE_FIELD = "gridcode"

# Aspect suitability scores. Aspect values are expected in degrees.
# North wraps around 0 degrees, so it is represented by two ranges.
ASPECT_SCORE_RANGES = [
    (-1.5, -0.5, 3),      # Flat/no aspect
    (0.0, 45.0, 5),       # North
    (45.0, 90.0, 4),      # Northeast
    (90.0, 135.0, 3),     # East
    (135.0, 180.0, 2),    # Southeast
    (180.0, 225.0, 1),    # South
    (225.0, 270.0, 2),    # Southwest
    (270.0, 315.0, 3),    # West
    (315.0, 360.0001, 5), # North
]

# CORINE Land Cover suitability scores.
LAND_COVER_SCORE_VALUES = {
    **{code: 0 for code in range(111, 143)},
    211: 2,
    222: 2,
    212: 3,
    213: 3,
    221: 4,
    223: 4,
    231: 4,
    242: 4,
    243: 4,
    313: 8,
    324: 8,
    321: 9,
    323: 9,
    311: 9,
    331: 9,
    332: 9,
    312: 10,
    333: 10,
    334: 10,
    411: 9,
    421: 9,
    511: 8,
    512: 8,
    521: 6,
    523: 6,
}

# Raster processing settings.
# If CELL_SIZE is None, the Elevation raster cell size is used.
CELL_SIZE = None
RECLASS_METHOD = "equal_interval"  # equal_interval or quantile

# Whether larger normalized values mean better suitability for each criterion.
# Distance rasters are inverted by default so closer locations get higher suitability.
BENEFIT_CRITERIA = {
    "slope": False,
    "aspect": True,
    "altitude": True,
    "canopy": True,
    "temperature": True,
    "land_cover": True,
    "distance_to_road": False,
    "distance_to_city_center": False,
    "distance_to_fresh_water": False,
}

AHP_WEIGHTS = {
    "slope": 0.042,
    "aspect": 0.035,
    "altitude": 0.117,
    "canopy": 0.022,
    "temperature": 0.186,
    "land_cover": 0.099,
    "distance_to_road": 0.069,
    "distance_to_city_center": 0.077,
    "distance_to_fresh_water": 0.352,
}

CLASS_NAMES = {
    1: "Very Low",
    2: "Low",
    3: "Moderate",
    4: "High",
    5: "Very High",
}

