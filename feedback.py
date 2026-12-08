from fastapi import APIRouter
from pydantic import BaseModel

feedback_router = APIRouter(prefix="/api/feedback", tags=["Feedback"])
FEEDBACK_DB = []


class FeedbackCreate(BaseModel):
  org: str
  sender: str
  message: str


@feedback_router.post("/send")
def send_feedback(feedback: FeedbackCreate):
  FEEDBACK_DB.append(feedback.dict())
  return {"success": True, "message": "Feedback sent successfully!"}


@feedback_router.get("/list")
def get_feedback(org: str = None):
  if org:
    return {
        "success": True,
        "feedback": [f for f in FEEDBACK_DB if f["org"] == org],
    }
  return {"success": True, "feedback": FEEDBACK_DB}