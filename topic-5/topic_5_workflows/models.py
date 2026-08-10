"""Structured values exchanged by Topic 5 nodes."""

from typing import Literal

from pydantic import BaseModel, Field


class BriefPlan(BaseModel):
    title: str
    audience: str
    objective: str
    sections: list[str]


class BriefDraft(BaseModel):
    brief: str


class FinalBrief(BaseModel):
    brief: str
    review_summary: str


class Analysis(BaseModel):
    points: list[str]


class ReviewDecision(BaseModel):
    approved: bool
    feedback: str


class LoopWriterInput(BaseModel):
    request: str
    previous_draft: str = ""
    feedback: str = ""
    iteration: int = Field(ge=1, le=3)


RouteName = Literal["create", "review"]
