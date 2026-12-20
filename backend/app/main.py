
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.connections import router as connections_router
from app.api.routes.services import router as services_router
from app.api.routes.scenarios import router as scenarios_router
from app.api.routes.agent import router as agent_router

app = FastAPI(
    title="FrostGuard API",
    description="AI-powered fog-aware commute intelligence",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(connections_router)
app.include_router(services_router)
app.include_router(scenarios_router)
app.include_router(agent_router)

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "FrostGuard"
    }
