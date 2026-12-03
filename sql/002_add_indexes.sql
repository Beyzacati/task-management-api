CREATE INDEX ix_projects_owner_id
ON projects (owner_id);

CREATE INDEX ix_tasks_project_id_id
ON tasks (project_id, id);

CREATE INDEX ix_tasks_project_id_status_id
ON tasks (project_id, status, id);