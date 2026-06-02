"""
FastAPI server for the Code-to-Flowchart tool.
Serves both the API and the frontend static files.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from models import ParseRequest, ParseResponse, FlowchartData, FlowchartNode, FlowchartEdge
from parsers import get_parser

app = FastAPI(title="Code-to-Flowchart", version="1.0.0")

# ---- API routes ----

@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/parse", response_model=ParseResponse)
async def parse_code(request: ParseRequest):
    """Parse source code and return flowchart nodes + edges."""
    if not request.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty")

    try:
        parser = get_parser(request.language)
        flowchart = parser.parse(request.code)
        data = flowchart.to_dict()

        return ParseResponse(
            success=True,
            flowchart=FlowchartData(
                nodes=[FlowchartNode(id=n["id"], type=n["type"], label=n["label"])
                       for n in data["nodes"]],
                edges=[FlowchartEdge(id=e["id"], source=e["source"],
                                     target=e["target"], label=e.get("label"))
                       for e in data["edges"]],
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        return ParseResponse(success=False, error=f"Parse error: {str(e)}")


# ---- Serve frontend static files ----
STATIC_DIR = Path(__file__).parent / "static"

if STATIC_DIR.exists() and list(STATIC_DIR.iterdir()):
    # Serve built frontend assets
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        """Serve frontend SPA — all non-API routes return index.html."""
        file_path = STATIC_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(STATIC_DIR / "index.html")
else:
    # Dev mode: no static files, just API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
