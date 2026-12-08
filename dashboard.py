from fastapi import APIRouter

dashboard_router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@dashboard_router.get("/reports")
def get_reports():
  return {
      "success": True,
      "reports": [{
          "id": 1,
          "title": "Annual Statistical Summary",
          "date": "2026-06-01",
      }],
  }