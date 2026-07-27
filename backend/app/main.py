"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_frames import router as frames_router
from app.api.routes_layers import router as layers_router
from app.config import API_HOST, API_PORT

app = FastAPI(
    title="Pakistan Nowcasting Dashboard API",
    description="Serves colorized MSG infrared frames for map overlay",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(frames_router)
app.include_router(layers_router)


@app.get("/")
def root():
    return {
        "service": "nowcasting-dashboard",
        "endpoints": {
            "timestamps": "/api/timestamps",
            "frame_image": "/api/frames/{frame_id}/image",
            "frame_bounds": "/api/frames/{frame_id}/bounds",
            "legend": "/api/legend",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=API_HOST, port=API_PORT, reload=True)
