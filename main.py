from fastapi import FastAPI, Depends, status, HTTPException,Query
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Literal

from dependencies import get_current_user
from database import get_db
from models import Project, Task, User
from schemas import (
    ProjectUpdate,
    ProjectCreate,
    ProjectResponse,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    UserCreate,
    UserResponse,
    UserLogin,
    TokenResponse,
)

from sqlalchemy.exc import IntegrityError

from security import (
    hash_password, 
    verify_password,
    create_access_token,
)

app = FastAPI(title="Task Managamenet API")

@app.post(
    "/projects",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)

def creat_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(
        name = data.name,
        description = data.description,
        owner_id = current_user.id,
    )

    try:
        db.add(project)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(project)

    return project

@app.get("/projects", response_model=list[ProjectResponse])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Project)
        .where(Project.owner_id == current_user.id)
        .order_by(Project.id)
    )

    projects = db.scalars(query).all()

    return projects

@app.get(
    "/projects/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.get(Project, project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Proje bulunamadı.",
        )

    return project

@app.patch(
    "/projects/{project_id}",
    response_model=ProjectResponse,
)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.get(Project, project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Proje bulunamadi",
        )

    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(project, field, value)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(project)

    return project

@app.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.get(Project, project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Proje bulunamadı.",
        )

    try:
        db.delete(project)
        db.commit()
    except Exception:
        db.rollback()
        raise


@app.post(
    "/projects/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    project_id: int,
    data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.get(Project, project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Proje bulunamadı.",
        )

    task = Task(
        project_id = project.id,
        title = data.title,
        description = data.description,
        status = data.status,
    )

    try:
        db.add(task)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(task)

    return task

@app.get(
    "/projects/{project_id}/tasks",
    response_model=list[TaskResponse],
)
def list_tasks(
    project_id: int,
    task_status: Literal["todo", "in_progress", "done"] | None = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.get(Project, project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Proje bulunamadı.",
        )

    query = select(Task).where(
        Task.project_id == project_id
    )

    if task_status is not None:
        query = query.where(Task.status == task_status)

    query = (
        query
        .order_by(Task.id)
        .limit(limit)
        .offset(offset)
    )

    tasks = db.scalars(query).all()

    return tasks

@app.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Görev bulunamadı.",
        )

    project = db.get(Project, task.project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Görev bulunamadı.",
        )

    changes = data.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(task, field, value)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(task)

    return task

@app.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Görev bulunamadı.",
        )

    project = db.get(Project, task.project_id)

    if project is None or project.owner_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Görev bulunamadı.",
        )

    try:
        db.delete(task)
        db.commit()
    except Exception:
        db.rollback()
        raise

@app.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    data: UserCreate,
    db: Session = Depends(get_db),
):
    existing_user = db.scalar(
        select(User).where(User.email == str(data.email))
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=409,
            detail="Bu e-posta adresi zaten kayıtlı.",
        )

    user = User(
        email=str(data.email),
        password_hash=hash_password(data.password),
    )

    try:
        db.add(user)
        db.commit()
    except IntegrityError as error:
        db.rollback()

        if (
            getattr(error.orig, "sqlstate", None) == "23505"
            and getattr(
                getattr(error.orig, "diag", None),
                "constraint_name",
                None,
            ) == "uq_users_email"
        ):
            raise HTTPException(
                status_code=409,
                detail="Bu e-posta adresi zaten kayıtlı.",
            ) from error

        raise
    except Exception:
        db.rollback()
        raise

    db.refresh(user)

    return user

@app.post(
    "/auth/login",
    response_model=TokenResponse,
)
def login_user(
    data: UserLogin,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(data.email))
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="E-posta veya parola hatali.",
        )

    password_correct = verify_password(
        data.password,
        user.password_hash,
    )

    if not password_correct:
        raise HTTPException(
            status_code=401,
            detail="E-posta veya parola hatali."
        )

    access_token = create_access_token(user.id)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )

@app.get(
    "/users/me",
    response_model=UserResponse,
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user