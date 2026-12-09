# GRIDEH-SD application architecture

```mermaid
flowchart LR
    U[React browser] --> V[Vite same-origin API proxy]
    V --> F[FastAPI boundary and typed options]
    F --> A[Allowlisted asset registry]
    F --> W[Two bounded processing slots]
    A --> W
    W --> R[Existing RDH and typed payload services]
    R --> S[Expiring session artifacts]
    S --> U
    C[Reviewed aggregate JSON] --> F
```

The application delegates embedding and recovery to Day 3 GRDH PNG v1
and Day 4 GRPL v1. The browser downloads the backend's verified PNG
bytes. Visualization previews use separate bounded arrays and temporary
renderings. Plotly's optional 3D view loads on demand.

The local registry validates installed research checkpoint identities
against the Day 3 record and reuses loaded predictors. The public-demo
profile uses independent synthetic region centroids and procedural inputs.
Application logic does not load the research dataset or independent test
images. Reviewed aggregates are exported before runtime.
