from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api import routes
from models import database # Initialize DB

app = FastAPI(title="Unstructured to Structured API", description="AI Agent conversion API")

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the API router
app.include_router(routes.router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Welcome to the Unstructured-to-Structured AI API. Visit /docs for the Swagger UI."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
