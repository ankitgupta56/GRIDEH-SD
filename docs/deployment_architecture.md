# Deployment architecture

```mermaid
flowchart LR
    Browser -->|HTTPS| Render[Render TLS boundary]
    Render -->|HTTP 8080| Nginx
    Nginx --> Frontend[React static assets]
    Nginx -->|127.0.0.1:8000| API[One FastAPI worker]
    API --> Store[Bounded in-memory sessions]
    API --> CPU[Procedural fixtures and classical prediction]
    API --> Charts[Reviewed aggregate JSON]
```

The local Windows launcher remains separate. It binds to loopback and supports
installed CUDA models, native PNGs, the research gallery, and configured Gemini.
The public Docker launcher forces demo mode, uses CPU predictors, and strips
Gemini configuration. The API shares the browser origin through Nginx.
