from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import IncidentReport, Resource, User, get_db, init_db

UPLOAD_DIR = Path(os.getenv("LOCAL_UPLOAD_DIR", "./uploads"))
S3_BUCKET = os.getenv("AWS_S3_BUCKET", "").strip()


class RegisterIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="volunteer", pattern="^(volunteer|coordinator)$")


class LoginIn(BaseModel):
    email: str
    password: str


class ResourceIn(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=64)
    quantity: int = Field(..., ge=0)
    location: str = Field(..., min_length=2, max_length=160)
    status: str = Field(default="available", pattern="^(available|dispatched|depleted)$")


class ResourceOut(ResourceIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    updated_at: datetime


class IncidentIn(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    location: str = Field(..., min_length=2, max_length=160)
    severity: str = Field(default="medium", pattern="^(low|medium|critical)$")
    description: str = ""
    media_url: str = ""


class IncidentOut(IncidentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reported_by: str
    status: str
    created_at: datetime


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="Disaster Relief Management Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "disaster-relief-platform"}


@app.post("/api/v1/auth/register", status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role},
    }


@app.post("/api/v1/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role},
    }


@app.get("/api/v1/resources", response_model=list[ResourceOut])
def list_resources(db: Session = Depends(get_db)):
    return list(db.scalars(select(Resource).order_by(desc(Resource.updated_at))))


@app.post("/api/v1/resources", response_model=ResourceOut, status_code=201)
def create_resource(
    payload: ResourceIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "coordinator":
        raise HTTPException(status_code=403, detail="Only coordinators can add relief resources")
    row = Resource(**payload.model_dump(), updated_at=datetime.now(timezone.utc))
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/incidents", response_model=list[IncidentOut])
def list_incidents(db: Session = Depends(get_db)):
    return list(db.scalars(select(IncidentReport).order_by(desc(IncidentReport.created_at))))


@app.post("/api/v1/incidents", response_model=IncidentOut, status_code=201)
def create_incident(
    payload: IncidentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = IncidentReport(
        **payload.model_dump(),
        reported_by=user.email,
        status="open",
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.post("/api/v1/incidents/upload-media")
async def upload_media(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
):
    ext = Path(file.filename or "upload.bin").suffix[:12]
    key = f"incidents/{uuid.uuid4().hex}{ext}"
    data = await file.read()

    if S3_BUCKET:
        import boto3

        region = os.getenv("AWS_REGION", "ap-south-1")
        s3 = boto3.client("s3", region_name=region)
        s3.put_object(Bucket=S3_BUCKET, Key=key, Body=data, ContentType=file.content_type or "application/octet-stream")
        return {"storage": "s3", "media_url": f"https://{S3_BUCKET}.s3.{region}.amazonaws.com/{key}"}

    dest = UPLOAD_DIR / Path(key).name
    dest.write_bytes(data)
    return {"storage": "local", "media_url": f"/uploads/{dest.name}"}
