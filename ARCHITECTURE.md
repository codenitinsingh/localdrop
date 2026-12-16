# Architecture — LocalDrop

See [docs/01-ARCHITECTURE.md](docs/01-ARCHITECTURE.md) for the full system blueprint, resource budget, and data-flow details.

```mermaid
flowchart LR
    Mobile["Mobile PWA + OS Share Sheet"] -->|"POST /share-target (*/*)"| API["FastAPI + Uvicorn (:8080)"]
    Desktop["Desktop Glassmorphic UI"] <-->|"WebSocket /ws"| API
    Mobile <-->|"WebSocket /ws"| API
    API -->|"1 MB Chunk Stream"| Disk[("~/Downloads/LocalDrop")]
    FTP["pyftpdlib Bridge (:2121)"] --> Disk
```
