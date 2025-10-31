import uuid
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import Column, JSON

from pydantic import EmailStr
from sqlmodel import Field, Relationship, SQLModel


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    activities: list["Activity"] = Relationship(back_populates="creator", cascade_delete=True)
    updated_pages: list["Page"] = Relationship(back_populates="updater")


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


# Activity Models
class ActivityBase(SQLModel):
    title: str
    slug: str = Field(index=True)
    excerpt: Optional[str] = None
    body_md: Optional[str] = None
    hero_image_url: Optional[str] = None
    hero_alt: Optional[str] = None
    tags: Optional[List[str]] = Field(default_factory=list, sa_column=Column(JSON))
    is_published: bool = False
    published_at: Optional[datetime] = None
    created_by: Optional[uuid.UUID] = Field(default=None, foreign_key="user.id")


class Activity(ActivityBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    images: List["ActivityImage"] = Relationship(back_populates="activity")
    creator: Optional["User"] = Relationship(back_populates="activities")

    def __repr__(self) -> str:
        return f"<Activity(id={self.id}, title='{self.title}', published={self.is_published})>"


class ActivityImageBase(SQLModel):
    image_url: str
    width: Optional[int] = None
    height: Optional[int] = None
    alt_text: Optional[str] = None
    sort_order: int = 0


class ActivityImage(ActivityImageBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    activity_id: int = Field(foreign_key="activity.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    activity: Activity = Relationship(back_populates="images")

    def __repr__(self) -> str:
        return f"<ActivityImage(id={self.id}, activity_id={self.activity_id})>"


class ActivityCreate(ActivityBase):
    tags: Optional[List[str]] = Field(default_factory=list)


class ActivityUpdate(SQLModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    excerpt: Optional[str] = None
    body_md: Optional[str] = None
    hero_image_url: Optional[str] = None
    hero_alt: Optional[str] = None
    tags: Optional[List[str]] = None
    is_published: Optional[bool] = None


class ActivityPublic(ActivityBase):
    id: int
    created_at: datetime
    updated_at: datetime
    images: List[ActivityImage] = []


class ActivitiesPublic(SQLModel):
    activities: List[ActivityPublic]
    count: int


class ActivityImageCreate(ActivityImageBase):
    pass


class ActivityImagePublic(ActivityImageBase):
    id: int
    activity_id: int
    created_at: datetime


# Page Models
class PageBase(SQLModel):
    title: str
    body_md: str


class Page(PageBase, table=True):
    key: str = Field(primary_key=True)  # visi-misi, sejarah, struktur
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: Optional[uuid.UUID] = Field(default=None, foreign_key="user.id")

    # Relationships
    updater: Optional["User"] = Relationship(back_populates="updated_pages")

    def __repr__(self) -> str:
        return f"<Page(key='{self.key}', title='{self.title}')>"


class PageUpdate(SQLModel):
    title: Optional[str] = None
    body_md: Optional[str] = None


class PagePublic(PageBase):
    key: str
    updated_at: datetime
