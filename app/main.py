from fastapi import FastAPI
from .routers import agents, tools

app = FastAPI(
    title="Mini Agent Platform",
    description="A multi-tenant API for managing AI Agents and Tools.",
    version="1.0.0"
)

# Include the routers
app.include_router(agents.router)
app.include_router(tools.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Mini Agent Platform API. Go to /docs for Swagger UI."}
