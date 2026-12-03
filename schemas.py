from pydantic import (
    BaseModel, 
    ConfigDict, 
    Field, 
    field_validator,
    model_validator,
    EmailStr,
)

from typing import Literal

class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid") #"forbid" semada bulunmayan alanlarin gonderilmesini yasaklar

    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        if isinstance(value, str): #gelen degerin metin olup olmadigi kontrol edilir
            return value.strip()

        return value

class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    name: str
    description: str | None

class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=120,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        if value is None:
            raise ValueError("Proje adi null olamaz")

        if isinstance(value, str):
            return value.strip()

        return value

    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("En az bir alan gondermelisin")

        return self

class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        min_length=1,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    status: Literal["todo", "in_progress", "done"] = "todo"

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None
    status: Literal["todo", "in_progress", "done"]

class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    status: Literal["todo", "in_progress", "done"] | None = None

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value):
        if value is None:
            raise ValueError("Gorev basligi null olamaz")

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("status", mode="before")
    @classmethod
    def check_status(cls, value):
        if value is None:
            raise ValueError("Gorev durumu null olamaz")

        return value

    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("En az bir alan gondermelisin.")

        return self

class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)

    password: str = Field(
        min_length=12,
        max_length=128,
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()

        return value

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr

class UserLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)

    password: str = Field(
        min_length=1,
        max_length=128,
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()

        return value

class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
