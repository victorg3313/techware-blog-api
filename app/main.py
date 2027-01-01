import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.api.v1.auth import router as auth_router
from app.api.v1.comments import router as comments_router
from app.api.v1.posts import router as posts_router
from app.api.v1.taxonomies import router as taxonomies_router
from app.api.v1.users import router as users_router
from app.core.exceptions import register_exception_handlers
from app.core.limiter import limiter

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

APP_NAME = os.getenv("APP_NAME", "TECHWARE Blog API")
CORS_ORIGINS_RAW = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173",
)
CORS_ORIGINS = [origin.strip() for origin in CORS_ORIGINS_RAW.split(",") if origin.strip()]

app = FastAPI(
    title=APP_NAME,
    description="API REST para TECHWARE Blog con autenticación JWT, RBAC, caché y rate limiting.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"https://.*\.(vercel\.app|netlify\.app|onrender\.com)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={
            "error": {
                "code": "TOO_MANY_REQUESTS",
                "message": "Demasiadas peticiones. Intenta de nuevo más tarde.",
            }
        },
        headers={"Retry-After": "60"},
    )


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(taxonomies_router)
app.include_router(posts_router)
app.include_router(comments_router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": APP_NAME,
        "environment": os.getenv("ENV", "development"),
    }