"""API Gateway - single entry point that forwards client requests to the right microservice via httpx."""
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware

ROUTES = {
    "departments": os.getenv("DEPARTMENT_SERVICE_URL", "http://127.0.0.1:8001"),
    "employees": os.getenv("EMPLOYEE_SERVICE_URL", "http://127.0.0.1:8002"),
}

# Hop-by-hop headers must not be forwarded by a proxy (RFC 9110).
HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailer", "transfer-encoding", "upgrade", "host", "content-length",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=10.0)
    yield
    await app.state.http.aclose()


app = FastAPI(title="API Gateway", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.api_route("/{resource}", methods=["GET", "POST"])
@app.api_route("/{resource}/{rest:path}", methods=["GET", "POST"])
async def proxy(resource: str, request: Request, rest: str = ""):
    base_url = ROUTES.get(resource)
    if base_url is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No service for '/{resource}'")

    url = f"{base_url}/{resource}" + (f"/{rest}" if rest else "")
    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP}

    try:
        upstream = await app.state.http.request(
            request.method,
            url,
            params=request.query_params,
            headers=headers,
            content=await request.body(),
        )
    except httpx.RequestError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f"'{resource}' service unavailable")

    resp_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in HOP_BY_HOP | {"content-encoding"}}
    return Response(content=upstream.content, status_code=upstream.status_code, headers=resp_headers)
