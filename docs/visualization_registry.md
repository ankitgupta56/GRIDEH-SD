# Visualization registry

The authoritative static registry is
`backend/research_data/registry.json`. Each entry records identifier,
title, page, source, scope, series, unit, chart type, privacy classification
and export availability. Operational image previews and region maps are
computed separately from the user's current input.

Output families include training-only EDA, predictor training and fixed
validation performance, Day 3 region fit and embedding validation, and
Day 4 full-primary and matched test comparisons. Figures distinguish
classical pixel prediction from tumor classification.

Aggregate curves are exposed as Recharts views with data tables and PNG
and CSV exports. The collection excludes patient-level rows and original private
figure crops. The build script extracts specific permitted aggregate
columns and never writes group identifiers or source paths to public JSON.
