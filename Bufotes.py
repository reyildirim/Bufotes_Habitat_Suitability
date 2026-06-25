"""
Bufotes viridis GIS suitability workflow.

Run with the ArcGIS Pro Python environment because this script uses arcpy and
the Spatial Analyst extension.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

try:
    import arcpy
    from arcpy.sa import (
        Con,
        EucDistance,
        ExtractValuesToPoints,
        IsNull,
        RemapRange,
        RemapValue,
        Reclassify,
        Raster,
        SetNull,
        Slice,
    )
except ImportError as exc:
    raise ImportError(
        "ArcPy is required. Run this script with the ArcGIS Pro Python "
        "environment, for example: propy Bufotes.py"
    ) from exc

from config import (
    AHP_WEIGHTS,
    ASPECT_SCORE_RANGES,
    BENEFIT_CRITERIA,
    CELL_SIZE,
    CLASS_NAMES,
    INPUT_GDB,
    LAND_COVER_SCORE_VALUES,
    LAND_COVER_VALUE_FIELD,
    LAYERS,
    OUTPUT_DIR,
    OUTPUT_GDB_NAME,
    RECLASS_METHOD,
)


DERIVED_RASTERS = {
    "altitude": "Elevation",
    "slope": "Slope",
    "aspect": "Aspect_Score",
    "canopy": "Canopy",
    "temperature": "Temperature",
    "land_cover_raw": "Land_Cover_Raster",
    "land_cover": "Land_Cover_Score",
    "distance_to_road": "Distance_to_Road",
    "distance_to_city_center": "Distance_to_City_Center",
    "distance_to_fresh_water": "Distance_to_Fresh_Water",
}


def gdb_path(gdb: Path, dataset_name: str) -> str:
    return str(gdb / dataset_name)


def ensure_exists(path: str, label: str) -> None:
    if not arcpy.Exists(path):
        raise FileNotFoundError(f"{label} not found: {path}")


def create_output_workspace() -> tuple[Path, str]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_gdb = OUTPUT_DIR / OUTPUT_GDB_NAME
    if not arcpy.Exists(str(output_gdb)):
        arcpy.management.CreateFileGDB(str(OUTPUT_DIR), OUTPUT_GDB_NAME)
    return OUTPUT_DIR, str(output_gdb)


def configure_environment(reference_raster: str, output_gdb: str) -> None:
    desc = arcpy.Describe(reference_raster)
    arcpy.env.workspace = output_gdb
    arcpy.env.overwriteOutput = True
    arcpy.env.snapRaster = reference_raster
    arcpy.env.extent = reference_raster
    arcpy.env.outputCoordinateSystem = desc.spatialReference
    arcpy.env.cellSize = CELL_SIZE or desc.meanCellWidth
    arcpy.env.mask = reference_raster


def copy_base_rasters(input_paths: dict[str, str], output_gdb: str) -> dict[str, str]:
    base_map = {
        "altitude": "elevation",
        "slope": "slope",
        "canopy": "canopy",
        "temperature": "temperature",
    }
    outputs = {}

    for criterion, input_key in base_map.items():
        out_path = gdb_path(Path(output_gdb), DERIVED_RASTERS[criterion])
        arcpy.management.CopyRaster(input_paths[input_key], out_path)
        outputs[criterion] = out_path

    return outputs


def project_features_if_needed(feature_path: str, reference_raster: str, output_gdb: str, out_name: str) -> str:
    feature_sr = arcpy.Describe(feature_path).spatialReference
    raster_sr = arcpy.Describe(reference_raster).spatialReference
    out_path = gdb_path(Path(output_gdb), out_name)

    if feature_sr.factoryCode == raster_sr.factoryCode and feature_sr.name == raster_sr.name:
        arcpy.management.CopyFeatures(feature_path, out_path)
    else:
        arcpy.management.Project(feature_path, out_path, raster_sr)

    return out_path


def feature_to_raster(feature_path: str, value_field: str, out_path: str) -> str:
    fields = {field.name.lower() for field in arcpy.ListFields(feature_path)}
    if value_field.lower() not in fields:
        raise ValueError(
            f"Field '{value_field}' was not found in {feature_path}. "
            "Update LAND_COVER_VALUE_FIELD in config.py."
        )

    arcpy.conversion.FeatureToRaster(feature_path, value_field, out_path, arcpy.env.cellSize)
    return out_path


def score_aspect_raster(aspect_path: str, out_path: str) -> str:
    remap = RemapRange([list(row) for row in ASPECT_SCORE_RANGES])
    scored = Reclassify(aspect_path, "VALUE", remap, "NODATA")
    scored = Con(IsNull(Raster(aspect_path)), 3, scored)
    scored.save(out_path)
    return out_path


def score_land_cover_raster(land_cover_raster: str, out_path: str) -> str:
    remap = RemapValue([[code, score] for code, score in sorted(LAND_COVER_SCORE_VALUES.items())])
    scored = Reclassify(land_cover_raster, "VALUE", remap, "NODATA")
    scored.save(out_path)
    return out_path

def distance_raster(feature_path: str, out_path: str) -> str:
    distance = EucDistance(feature_path, cell_size=arcpy.env.cellSize)
    distance.save(out_path)
    return out_path


def preprocess_layers(input_paths: dict[str, str], output_gdb: str) -> dict[str, str]:
    reference = input_paths["elevation"]
    rasters = copy_base_rasters(input_paths, output_gdb)

    land_cover_fc = project_features_if_needed(
        input_paths["land_cover"],
        reference,
        output_gdb,
        "Land_Cover_Project",
    )
    roads_fc = project_features_if_needed(
        input_paths["road_network"],
        reference,
        output_gdb,
        "Road_Network_Project",
    )
    waterways_fc = project_features_if_needed(
        input_paths["waterways"],
        reference,
        output_gdb,
        "Waterways_Project",
    )
    city_fc = project_features_if_needed(
        input_paths["district_center"],
        reference,
        output_gdb,
        "District_Center_Project",
    )

    rasters["aspect"] = score_aspect_raster(
        input_paths["aspect"],
        gdb_path(Path(output_gdb), DERIVED_RASTERS["aspect"]),
    )

    land_cover_raster = feature_to_raster(
        land_cover_fc,
        LAND_COVER_VALUE_FIELD,
        gdb_path(Path(output_gdb), DERIVED_RASTERS["land_cover_raw"]),
    )
    rasters["land_cover"] = score_land_cover_raster(
        land_cover_raster,
        gdb_path(Path(output_gdb), DERIVED_RASTERS["land_cover"]),
    )
    rasters["distance_to_road"] = distance_raster(
        roads_fc,
        gdb_path(Path(output_gdb), DERIVED_RASTERS["distance_to_road"]),
    )
    rasters["distance_to_fresh_water"] = distance_raster(
        waterways_fc,
        gdb_path(Path(output_gdb), DERIVED_RASTERS["distance_to_fresh_water"]),
    )
    rasters["distance_to_city_center"] = distance_raster(
        city_fc,
        gdb_path(Path(output_gdb), DERIVED_RASTERS["distance_to_city_center"]),
    )

    return rasters


def raster_min_max(raster_path: str) -> tuple[float, float]:
    arcpy.management.CalculateStatistics(raster_path)
    minimum = float(arcpy.management.GetRasterProperties(raster_path, "MINIMUM").getOutput(0))
    maximum = float(arcpy.management.GetRasterProperties(raster_path, "MAXIMUM").getOutput(0))
    if not math.isfinite(minimum) or not math.isfinite(maximum):
        raise ValueError(f"Could not read min/max from raster: {raster_path}")
    return minimum, maximum


def normalize_raster(raster_path: str, out_path: str, benefit: bool = True) -> str:
    minimum, maximum = raster_min_max(raster_path)
    raster = Raster(raster_path)

    if maximum == minimum:
        normalized = SetNull(IsNull(raster), 0.5)
    elif benefit:
        normalized = (raster - minimum) / (maximum - minimum)
    else:
        normalized = (maximum - raster) / (maximum - minimum)

    normalized = SetNull(IsNull(raster), normalized)
    normalized.save(out_path)
    return out_path


def normalize_all(rasters: dict[str, str], output_gdb: str) -> dict[str, str]:
    normalized = {}
    for criterion, raster_path in rasters.items():
        out_path = gdb_path(Path(output_gdb), f"{criterion}_norm")
        normalized[criterion] = normalize_raster(
            raster_path,
            out_path,
            benefit=BENEFIT_CRITERIA.get(criterion, True),
        )
    return normalized


def validate_weights(normalized_rasters: dict[str, str]) -> None:
    missing = set(AHP_WEIGHTS) - set(normalized_rasters)
    if missing:
        raise ValueError(f"AHP weights reference missing rasters: {sorted(missing)}")

    total = sum(AHP_WEIGHTS.values())
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"AHP weights must sum to 1.0. Current sum: {total:.6f}")


def weighted_sum(normalized_rasters: dict[str, str], output_gdb: str) -> str:
    validate_weights(normalized_rasters)
    suitability = None

    for criterion, weight in AHP_WEIGHTS.items():
        term = Raster(normalized_rasters[criterion]) * weight
        suitability = term if suitability is None else suitability + term

    out_path = gdb_path(Path(output_gdb), "Suitability_Map")
    suitability.save(out_path)
    return out_path


def class_breaks_equal_interval(raster_path: str, classes: int = 5) -> list[list[float | int]]:
    minimum, maximum = raster_min_max(raster_path)
    if maximum == minimum:
        maximum = minimum + 1.0
    step = (maximum - minimum) / classes
    remap = []

    for index in range(classes):
        lower = minimum + (step * index)
        upper = minimum + (step * (index + 1))
        if index == classes - 1:
            upper = maximum + 1e-12
        remap.append([lower, upper, index + 1])

    return remap


def reclassify_suitability(suitability_raster: str, output_gdb: str) -> str:
    out_path = gdb_path(Path(output_gdb), "Suitability_Map_5Class")

    if RECLASS_METHOD.lower() == "quantile":
        classified = Slice(Raster(suitability_raster), 5, "EQUAL_AREA")
        classified.save(out_path)
    else:
        remap = RemapRange(class_breaks_equal_interval(suitability_raster, 5))
        classified = Reclassify(suitability_raster, "VALUE", remap, "NODATA")
        classified.save(out_path)

    arcpy.management.BuildRasterAttributeTable(out_path, "Overwrite")
    existing_fields = {field.name for field in arcpy.ListFields(out_path)}
    if "Class_Name" not in existing_fields:
        arcpy.management.AddField(out_path, "Class_Name", "TEXT", field_length=20)

    with arcpy.da.UpdateCursor(out_path, ["Value", "Class_Name"]) as cursor:
        for value, _ in cursor:
            cursor.updateRow([value, CLASS_NAMES.get(int(value), "Unknown")])

    return out_path


def validation_table(validation_points: str, class_raster: str, output_gdb: str, output_dir: Path) -> tuple[str, Path]:
    projected_points = project_features_if_needed(
        validation_points,
        class_raster,
        output_gdb,
        "Bufotes_Viridis_Project",
    )
    extracted_points = gdb_path(Path(output_gdb), "Bufotes_Viridis_Suitability_Extract")
    ExtractValuesToPoints(projected_points, class_raster, extracted_points, "NONE", "VALUE_ONLY")

    table_path = gdb_path(Path(output_gdb), "Bufotes_Viridis_Suitability_Validation")
    if arcpy.Exists(table_path):
        arcpy.management.Delete(table_path)
    arcpy.management.CreateTable(output_gdb, "Bufotes_Viridis_Suitability_Validation")
    arcpy.management.AddField(table_path, "Class_Value", "SHORT")
    arcpy.management.AddField(table_path, "Class_Name", "TEXT", field_length=20)
    arcpy.management.AddField(table_path, "Point_Count", "LONG")

    counts = {value: 0 for value in CLASS_NAMES}
    with arcpy.da.SearchCursor(extracted_points, ["RASTERVALU"]) as cursor:
        for (value,) in cursor:
            if value is None or int(value) not in counts:
                continue
            counts[int(value)] += 1

    with arcpy.da.InsertCursor(table_path, ["Class_Value", "Class_Name", "Point_Count"]) as cursor:
        for value in sorted(CLASS_NAMES):
            cursor.insertRow([value, CLASS_NAMES[value], counts[value]])

    csv_path = output_dir / "Bufotes_Viridis_Suitability_Validation.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["Class_Value", "Class_Name", "Point_Count"])
        for value in sorted(CLASS_NAMES):
            writer.writerow([value, CLASS_NAMES[value], counts[value]])

    return table_path, csv_path


def collect_inputs() -> dict[str, str]:
    if not INPUT_GDB.exists():
        raise FileNotFoundError(f"Input geodatabase not found: {INPUT_GDB}")

    inputs = {key: gdb_path(INPUT_GDB, name) for key, name in LAYERS.items()}
    for key, path in inputs.items():
        ensure_exists(path, key)
    return inputs


def main() -> int:
    arcpy.CheckOutExtension("Spatial")
    try:
        inputs = collect_inputs()
        output_dir, output_gdb = create_output_workspace()
        configure_environment(inputs["elevation"], output_gdb)

        print("1/7 Input layers collected from Bufotes.gdb")
        print("2/7 Preprocessing layers and deriving raster criteria")
        criteria_rasters = preprocess_layers(inputs, output_gdb)

        print("3/7 Normalizing rasters to 0-1")
        normalized = normalize_all(criteria_rasters, output_gdb)

        print("4/7 AHP weights loaded from config.py")
        print("5/7 Running weighted sum")
        suitability = weighted_sum(normalized, output_gdb)

        print("6/7 Reclassifying Suitability_Map to 5 classes")
        suitability_5class = reclassify_suitability(suitability, output_gdb)

        print("7/7 Validating Bufotes_Viridis points against suitability classes")
        validation_gdb_table, validation_csv = validation_table(
            inputs["validation_points"],
            suitability_5class,
            output_gdb,
            output_dir,
        )

        print("\nWorkflow completed")
        print(f"Output geodatabase: {output_gdb}")
        print(f"Suitability map: {suitability}")
        print(f"Reclassified map: {suitability_5class}")
        print(f"Validation table: {validation_gdb_table}")
        print(f"Validation CSV: {validation_csv}")
        return 0
    finally:
        arcpy.CheckInExtension("Spatial")


if __name__ == "__main__":
    raise SystemExit(main())



