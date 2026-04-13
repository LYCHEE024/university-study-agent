"""
Main FastAPI application entry point for University Study Agent
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from app.core.config import settings
from app.api.endpoints import upload, comprehensive_learning, learning_magic, chat, orders
from app.api.routes import document, generate, sse
from app.routes import auth

# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-powered learning assistant for university students",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "University Study Agent API",
        "version": settings.VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected",  # TODO: Add actual DB check
        "vector_db": "connected"  # TODO: Add actual vector DB check
    }


# Include routers
app.include_router(auth.router, tags=["Authentication"])  # Add auth router
app.include_router(orders.router, prefix="/api", tags=["Orders"])  # Payment/Orders
app.include_router(upload.router, prefix="/api/upload", tags=["Upload"])
app.include_router(comprehensive_learning.router, prefix="/api/comprehensive-learning", tags=["Comprehensive Learning"])
app.include_router(learning_magic.router, prefix="/api/learning-magic", tags=["Learning Magic"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(document.router, prefix="/api", tags=["Document"])
app.include_router(generate.router, prefix="/api", tags=["Generate"])
app.include_router(sse.router, prefix="/api", tags=["SSE"])


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "message": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
