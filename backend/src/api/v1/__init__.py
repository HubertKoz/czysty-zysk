"""
API v1 — routery pogrupowane wg strony frontendowej.

  home.py      → HomePage  (/location, /enhance)
  knowledge.py → KnowledgePage + Eko-Asystent  (/knowledge/*)
  profile.py   → ProfilePage  (/profile/*)
  admin.py     → endpointy administracyjne  (/knowledge/admin/*)
"""

from fastapi import APIRouter
from src.api.v1.home import location_router, enhance_router
from src.api.v1 import knowledge, profile, admin

v1_router = APIRouter()

# HomePage
v1_router.include_router(location_router)
v1_router.include_router(enhance_router)

# KnowledgePage + chat
v1_router.include_router(knowledge.router)

# ProfilePage
v1_router.include_router(profile.router)

# Admin
v1_router.include_router(admin.router)
