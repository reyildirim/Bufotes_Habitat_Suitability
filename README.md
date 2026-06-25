# Bufotes viridis GIS Suitability Workflow

This folder contains an ArcGIS Pro / ArcPy workflow for generating a weighted
habitat suitability map from `Bufotes.gdb`.

## Inputs

Place `Bufotes.gdb` in this folder. The workflow expects these layers:

- `Elevation`
- `Slope`
- `Aspect`
- `Canopy`
- `Temperature`
- `Land Cover`
- `Road Network`
- `Waterways`
- `District Center`
- `Bufotes_Viridis`

Layer names and the Land Cover value field are configurable in `config.py`.

Open-source data sources are listed in [`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md).

## Outputs

Outputs are written to:

```text
outputs/Bufotes_Suitability.gdb
outputs/Bufotes_Viridis_Suitability_Validation.csv
```

Main products:

- `Aspect_Score`
- `Land_Cover_Score`
- `Suitability_Map`
- `Suitability_Map_5Class`
- `Bufotes_Viridis_Suitability_Validation`

## Run

Use the ArcGIS Pro Python environment:

```powershell
cd Bufotes
propy Bufotes.py
```

or run it from the ArcGIS Pro Python Command Prompt:

```powershell
python Bufotes.py
```

## Workflow

1. Read GIS layers from `Bufotes.gdb`.
2. Preprocess rasters, score Aspect and Land Cover, and convert vector layers to raster criteria.
3. Normalize every criterion raster to 0-1.
4. Load AHP-derived weights from `config.py`.
5. Run weighted sum and save `Suitability_Map`.
6. Reclassify `Suitability_Map` into `Very Low`, `Low`, `Moderate`, `High`, and `Very High`.
7. Overlay `Bufotes_Viridis` points with the 5-class suitability raster and export a validation table.

## Notes

- `Road Network`, `Waterways`, and `District Center` are converted to Euclidean
  distance rasters.
- Distance criteria are inverted during normalization, so closer cells receive
  higher suitability by default.
- If Land Cover uses a different numeric field, update
  `LAND_COVER_VALUE_FIELD` in `config.py`.


