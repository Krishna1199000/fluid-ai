"""FastAPI application entry point."""

import os

from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.routes import router
from app.utils.logger import setup_logging

load_dotenv()

setup_logging(os.getenv("LOG_LEVEL", "INFO"))

app = FastAPI(
    title="Enterprise AI Assistant",
    description=(
        "Production-quality AI backend for enterprise operations: "
        "employee lookup, ticket creation, report generation, and policy Q&A with RAG."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(router, tags=["Assistant"])
