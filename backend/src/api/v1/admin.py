"""Trasy API v1 dla administratora."""

from fastapi import APIRouter, BackgroundTasks
from src.controllers.knowledge import trigger_admin_import_controller
from src.services.sync_service import run_full_sync

router = APIRouter(prefix="/knowledge", tags=["admin"])

@router.post("/admin/import")
async def trigger_admin_import():
    """[ADMIN] Wyzwala automatyczne skanowanie katalogu data/articles i import do SQLite."""
    return trigger_admin_import_controller()

@router.post("/admin/sync-history")
async def trigger_admin_sync_history(background_tasks: BackgroundTasks):
    """[ADMIN] Wyzwala asynchroniczne pobieranie i synchronizację danych pomiarowych i historycznych do SQLite."""
    background_tasks.add_task(run_full_sync)
    return {"status": "success", "message": "Synchronizacja danych została uruchomiona w tle."}
