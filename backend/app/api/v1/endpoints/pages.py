from datetime import datetime
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_async_db, get_async_current_active_superuser
from app.models import User, PagePublic, PageUpdate, Page

router = APIRouter()


@router.get("/{key}", response_model=PagePublic)
async def read_page(
    *,
    db: AsyncSession = Depends(get_async_db),
    key: str,
) -> Any:
    """Get page by key (visi-misi, sejarah, struktur)."""
    statement = select(Page).where(Page.key == key)
    result = await db.exec(statement)
    page = result.first()

    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    return page


@router.patch("/{key}", response_model=PagePublic)
async def update_page(
    *,
    db: AsyncSession = Depends(get_async_db),
    key: str,
    page_in: PageUpdate,
    current_user: User = Depends(get_async_current_active_superuser),
) -> Any:
    """Update page content (admin only)."""
    statement = select(Page).where(Page.key == key)
    result = await db.exec(statement)
    page = result.first()

    if not page:
        # Create page if it doesn't exist
        page = Page(
            key=key,
            title=page_in.title or key.replace("-", " ").title(),
            body_md=page_in.body_md or "",
            updated_by=current_user.id,
        )
        db.add(page)
    else:
        # Update existing page
        update_data = page_in.model_dump(exclude_unset=True)
        update_data["updated_by"] = current_user.id
        update_data["updated_at"] = datetime.utcnow()

        for field, value in update_data.items():
            setattr(page, field, value)

    await db.commit()
    await db.refresh(page)

    return page


@router.get("/", response_model=List[PagePublic])
async def list_pages(
    *,
    db: AsyncSession = Depends(get_async_db),
) -> Any:
    """List all pages (admin)."""
    statement = select(Page)
    result = await db.exec(statement)
    pages = result.all()

    return pages