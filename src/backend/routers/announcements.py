"""
Endpoints for announcements management in the High School Management System API
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional, List
from datetime import datetime
from bson.objectid import ObjectId

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


@router.get("")
def get_active_announcements():
    """Get all currently active announcements (today's date between start_date and expiration_date)"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    announcements = []
    for announcement in announcements_collection.find():
        announcement_id = str(announcement.pop("_id"))
        
        # Check if announcement is active
        start_date = announcement.get("start_date", "")
        expiration_date = announcement.get("expiration_date", "")
        
        # If no start date, consider it available from the beginning
        is_active = True
        
        if start_date and today < start_date:
            is_active = False
        
        if expiration_date and today > expiration_date:
            is_active = False
        
        if is_active:
            announcement["id"] = announcement_id
            announcements.append(announcement)
    
    return announcements


@router.get("/all")
def get_all_announcements(teacher_username: Optional[str] = Query(None)):
    """Get all announcements (for management) - requires teacher authentication"""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")
    
    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")
    
    announcements = []
    for announcement in announcements_collection.find():
        announcement_id = str(announcement.pop("_id"))
        announcement["id"] = announcement_id
        announcements.append(announcement)
    
    return announcements


@router.post("")
def create_announcement(
    title: str,
    message: str,
    expiration_date: str,
    start_date: Optional[str] = None,
    teacher_username: Optional[str] = Query(None)
):
    """Create a new announcement - requires teacher authentication"""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")
    
    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")
    
    # Validate dates
    try:
        exp_date = datetime.strptime(expiration_date, "%Y-%m-%d")
        if start_date:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            if start > exp_date:
                raise HTTPException(
                    status_code=400, detail="Start date must be before expiration date")
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    
    announcement = {
        "title": title,
        "message": message,
        "expiration_date": expiration_date,
        "start_date": start_date,
        "created_by": teacher_username,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    result = announcements_collection.insert_one(announcement)
    
    return {
        "id": str(result.inserted_id),
        "title": announcement["title"],
        "message": announcement["message"],
        "expiration_date": announcement["expiration_date"],
        "start_date": announcement["start_date"],
        "created_by": announcement["created_by"],
        "created_at": announcement["created_at"]
    }


@router.put("/{announcement_id}")
def update_announcement(
    announcement_id: str,
    title: str,
    message: str,
    expiration_date: str,
    start_date: Optional[str] = None,
    teacher_username: Optional[str] = Query(None)
):
    """Update an announcement - requires teacher authentication"""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")
    
    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")
    
    # Validate dates
    try:
        exp_date = datetime.strptime(expiration_date, "%Y-%m-%d")
        if start_date:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            if start > exp_date:
                raise HTTPException(
                    status_code=400, detail="Start date must be before expiration date")
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    
    try:
        obj_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    announcement = announcements_collection.find_one({"_id": obj_id})
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    update_data = {
        "title": title,
        "message": message,
        "expiration_date": expiration_date,
        "start_date": start_date,
        "updated_by": teacher_username,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    result = announcements_collection.update_one(
        {"_id": obj_id},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=500, detail="Failed to update announcement")
    
    return {
        "id": announcement_id,
        "title": title,
        "message": message,
        "expiration_date": expiration_date,
        "start_date": start_date,
        "created_by": announcement.get("created_by"),
        "created_at": announcement.get("created_at"),
        "updated_by": teacher_username,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    teacher_username: Optional[str] = Query(None)
):
    """Delete an announcement - requires teacher authentication"""
    if not teacher_username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")
    
    teacher = teachers_collection.find_one({"_id": teacher_username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid teacher credentials")
    
    try:
        obj_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    result = announcements_collection.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    return {"message": "Announcement deleted successfully"}
