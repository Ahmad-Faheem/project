"""
Pydantic schemas = the shape of data entering and leaving the API.
FastAPI validates every request against these automatically.
"""
from datetime import datetime

from pydantic import BaseModel, HttpUrl


class ShortenRequest(BaseModel):
    # HttpUrl only accepts http:// or https:// URLs.
    # "javascript:alert(1)" or "ftp://..." are rejected with HTTP 422 before our code runs.
    long_url: HttpUrl


class ShortenResponse(BaseModel):
    short_code: str
    short_url: str
    long_url: str


class LinkPreview(BaseModel):
    short_code: str
    long_url: str
    created_at: datetime
