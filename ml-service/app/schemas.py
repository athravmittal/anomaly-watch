from typing import Literal
from pydantic import BaseModel, Field

Architecture = Literal['lstm', 'transformer', 'hybrid']
class ProcessRequest(BaseModel):
    datasetId: str = Field(pattern=r'^[A-Za-z0-9_-]+$')
    files: list[str] = Field(min_length=1, max_length=20)
    inactivityMinutes: int = Field(default=60, ge=5, le=1440)
    timezone: str = 'UTC'
    fieldMap: dict[str, str] = Field(default_factory=dict)
class DatasetRequest(BaseModel):
    datasetId: str = Field(default='demo', pattern=r'^[A-Za-z0-9_-]+$')
class TrainRequest(DatasetRequest):
    architectures: list[Architecture] = Field(default_factory=lambda: ['lstm','transformer','hybrid'])
    epochs: int = Field(default=8, ge=1, le=100)
    hidden: int = Field(default=24, ge=8, le=128, multiple_of=4)
    layers: int = Field(default=1, ge=1, le=3)
    dropout: float = Field(default=0.1, ge=0, lt=0.8)
    batchSize: int = Field(default=32, ge=4, le=256)
    learningRate: float = Field(default=0.003, gt=0, le=0.1)
    optimizer: Literal['adam','adamw'] = 'adam'
    sequenceLength: int = Field(default=24, ge=8, le=128)
    seed: int = 42
class ScoreRequest(DatasetRequest):
    architecture: Architecture = 'hybrid'
    versionId: str | None = None
class ExplainRequest(ScoreRequest):
    sessionId: str
class TransferRequest(DatasetRequest):
    architecture: Architecture = 'hybrid'
    epochs: int = Field(default=4, ge=1, le=50)
    seed: int = 42

class HealthResponse(BaseModel):
    status: Literal['UP']
    service: str
class JobResponse(BaseModel):
    id: str
    kind: str
    status: Literal['QUEUED','RUNNING','COMPLETED','FAILED']
    progress: float = Field(ge=0,le=1)
    createdAt: str
    startedAt: str | None = None
    completedAt: str | None = None
    detail: str | None = None
    error: str | None = None
    result: dict | None = None
class FeatureContribution(BaseModel):
    feature: str
    error: float = Field(ge=0)
class EventEvidence(BaseModel):
    importance: float = Field(ge=0,le=1)
    attention: float | None = Field(default=None,ge=0,le=1)
class ScoreItem(BaseModel):
    sessionId: str
    score: float = Field(ge=0,le=1)
    reconstructionError: float = Field(ge=0)
    versionId: str
    architecture: Architecture
    explanation: str
    topSignal: str
    featureContributions: list[FeatureContribution]
    events: list[EventEvidence]
class ScoreResponse(BaseModel):
    datasetId: str
    architecture: Architecture
    versionId: str
    scores: list[ScoreItem]
