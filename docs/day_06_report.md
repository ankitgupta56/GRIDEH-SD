# Day 6 deployment report

The Day 6 public demo runs the frontend and CPU-only synthetic API in one
container with Nginx forwarding to a single isolated FastAPI worker. The
existing Windows research profile remains separate.

The rebuilt image passed local smoke and independently recovered the
original synthetic cover and text, RGB and offline report payloads with
zero errors. The same independent recovery checks passed on the Render
Free deployment at [grideh-sd-demo.onrender.com](https://grideh-sd-demo.onrender.com).
The secure demo supports the three classical predictors, procedural PNGs,
offline fictional reports and reviewed research aggregates.

- [Architecture](deployment_architecture.md)
- [Render guide and hosting comparison](deployment_guide.md)
- [Docker setup](docker_setup.md)
- [CI pipeline](ci_cd_pipeline.md)
- [Security](production_security.md)
- [Public demo limitations](public_demo_limitations.md)
- [Testing](deployment_testing_report.md)
- [Performance](deployment_performance.md)
- [Figures](day_06_figure_index.md)
- [Acceptance checklist](day6_final_acceptance.md)
