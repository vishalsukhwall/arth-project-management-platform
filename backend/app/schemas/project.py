from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserSummary(BaseModel):
    """Compact user representation embedded in project/task responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr


class ProjectCreateRequest(BaseModel):
    """Payload for creating a new project."""

    name: str = Field(..., min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project name cannot be empty")
        return cleaned


class ProjectUpdateRequest(BaseModel):
    """Payload for updating an existing project."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project name cannot be empty")
        return cleaned


class ProjectMemberAddRequest(BaseModel):
    """Payload to add a registered user to a project by email or user_id."""

    email: Optional[EmailStr] = None
    user_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[EmailStr]) -> Optional[str]:
        if value is None:
            return None
        return str(value).strip().lower()

    @model_validator(mode="after")
    def validate_identifier_present(self) -> "ProjectMemberAddRequest":
        if self.email is None and self.user_id is None:
            raise ValueError("Either 'email' or 'user_id' must be provided")
        return self


class ProjectMemberResponse(BaseModel):
    """Project member details."""

    id: int
    project_id: int
    user_id: int
    name: str
    email: EmailStr
    is_owner: bool
    joined_at: datetime


class ProjectResponse(BaseModel):
    """Project details with counts and owner metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    owner_id: int
    owner: UserSummary
    member_count: int
    task_count: int
    created_at: datetime
    updated_at: datetime
