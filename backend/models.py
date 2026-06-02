from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ParseRequest(BaseModel):
    language: str  # "python" | "c" | "cpp" | "java"
    code: str


class FlowchartNode(BaseModel):
    id: str
    type: str  # "start" | "end" | "process" | "decision" | "io"
    label: str


class FlowchartEdge(BaseModel):
    id: str
    source: str
    target: str
    label: Optional[str] = None


class FlowchartData(BaseModel):
    nodes: list[FlowchartNode]
    edges: list[FlowchartEdge]


class ParseResponse(BaseModel):
    success: bool
    flowchart: Optional[FlowchartData] = None
    error: Optional[str] = None
