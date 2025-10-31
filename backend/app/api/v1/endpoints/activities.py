from datetime import datetime
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_async_db, get_async_current_active_superuser
from app.models import (
    Activity, ActivityImage, User,
    ActivityCreate,
    ActivityPublic,
    ActivitiesPublic,
    ActivityUpdate,
    ActivityImageCreate,
)

router = APIRouter()


@router.get("/", response_model=ActivitiesPublic)
async def read_activities(
    *,
    db: AsyncSession = Depends(get_async_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    tag: Optional[str] = None,
) -> Any:
    """Retrieve activities with pagination, search, and tag filtering."""
    # Build the base query
    statement = select(Activity).where(Activity.is_published == True)

    # Add search filter
    if search:
        statement = statement.where(Activity.title.ilike(f"%{search}%"))

    # Add tag filter
    if tag:
        statement = statement.where(Activity.tags.contains([tag]))

    # Order by published_at DESC
    statement = statement.order_by(Activity.published_at.desc())

    # Apply pagination
    statement = statement.offset(skip).limit(limit)

    result = await db.exec(statement)
    activities = result.all()

    # Get total count
    count_statement = select(Activity).where(Activity.is_published == True)
    if search:
        count_statement = count_statement.where(Activity.title.ilike(f"%{search}%"))
    if tag:
        count_statement = count_statement.where(Activity.tags.contains([tag]))

    count_result = await db.exec(count_statement)
    count = len(count_result.all())

    return ActivitiesPublic(activities=activities, count=count)


@router.post("/", response_model=ActivityPublic)
async def create_activity(
    *,
    db: AsyncSession = Depends(get_async_db),
    activity_in: ActivityCreate,
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Create new activity (admin only)."""
    activity = Activity.model_validate(activity_in)
    activity.created_by = current_user.id

    if activity.is_published and not activity.published_at:
        activity.published_at = datetime.utcnow()

    db.add(activity)
    await db.commit()
    await db.refresh(activity)

    return activity


@router.get("/{slug}", response_model=ActivityPublic)
async def read_activity(
    *,
    db: AsyncSession = Depends(get_async_db),
    slug: str,
) -> Any:
    """Get activity by slug."""
    statement = select(Activity).where(
        Activity.slug == slug,
        Activity.is_published == True
    )
    result = await db.exec(statement)
    activity = result.first()

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    return activity


@router.patch("/{activity_id}", response_model=ActivityPublic)
async def update_activity(
    *,
    db: AsyncSession = Depends(get_async_db),
    activity_id: int,
    activity_in: ActivityUpdate,
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Update an activity (admin only)."""
    statement = select(Activity).where(Activity.id == activity_id)
    result = await db.exec(statement)
    activity = result.first()

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    update_data = activity_in.model_dump(exclude_unset=True)

    # Auto-set published_at when publishing
    if "is_published" in update_data and update_data["is_published"]:
        if not activity.published_at:
            update_data["published_at"] = datetime.utcnow()

    for field, value in update_data.items():
        setattr(activity, field, value)

    await db.commit()
    await db.refresh(activity)

    return activity


@router.post("/{activity_id}/publish", response_model=ActivityPublic)
async def publish_activity(
    *,
    db: AsyncSession = Depends(get_async_db),
    activity_id: int,
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Publish an activity (admin only)."""
    statement = select(Activity).where(Activity.id == activity_id)
    result = await db.exec(statement)
    activity = result.first()

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    if not activity.is_published:
        activity.is_published = True
        activity.published_at = datetime.utcnow()

    await db.commit()
    await db.refresh(activity)

    return activity


@router.post("/{activity_id}/images", response_model=List[ActivityImage])
async def add_activity_images(
    *,
    db: AsyncSession = Depends(get_async_db),
    activity_id: int,
    images: List[ActivityImageCreate],
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Add images to activity (admin only)."""
    statement = select(Activity).where(Activity.id == activity_id)
    result = await db.exec(statement)
    activity = result.first()

    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    activity_images = []
    for image_data in images:
        activity_image = ActivityImage(
            activity_id=activity_id,
            **image_data.model_dump()
        )
        db.add(activity_image)
        activity_images.append(activity_image)

    await db.commit()

    for activity_image in activity_images:
        await db.refresh(activity_image)

    return activity_images


@router.delete("/{activity_id}/images/{image_id}")
async def delete_activity_image(
    *,
    db: AsyncSession = Depends(get_async_db),
    activity_id: int,
    image_id: int,
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Delete an activity image (admin only)."""
    statement = select(ActivityImage).where(
        ActivityImage.id == image_id,
        ActivityImage.activity_id == activity_id
    )
    result = await db.exec(statement)
    image = result.first()

    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    await db.delete(image)
    await db.commit()

    return {"message": "Image deleted successfully"}