# FactWise Project Planner

A small Django-based project planner implementing the supplied `UserBase`, `TeamBase`, and `ProjectBoardBase` interfaces. It supports user and team management, team membership, project boards, task assignment/status changes, and a readable text export for each board.

## Design choices

- **Keep the supplied interfaces:** concrete `UserService`, `TeamService`, and `ProjectBoardService` classes extend the provided base classes. Methods accept JSON strings and return JSON strings, matching the assessment contract.
- **Simple local persistence:** records are stored in `db/data.json`, as requested. Writes use a temporary file followed by an atomic replace to reduce the chance of a partially written data file. The `db/` directory is created on first write.
- **Readable identifiers and relationships:** UUIDs avoid accidental ID collisions. Teams track member IDs; boards track task IDs; each task belongs to a board and is assigned to a team member.
- **Validation at the service layer:** names are checked case-insensitively for uniqueness, documented length limits are enforced, references must exist, teams are limited to 50 members, and a board can only close when every task is complete.
- **Django API:** a small Django URL/view layer exposes the service methods over JSON HTTP requests without adding a REST framework dependency.

## Assumptions

1. `add_task` requires `board_id` in addition to the task fields shown in the prompt, because a task must belong to a specific board and the interface does not otherwise identify the target board.
2. The team admin is automatically included as a team member and cannot be removed while they remain admin.
3. Empty descriptions are accepted, while names and titles must be non-empty after trimming whitespace.
4. IDs are UUID strings; timestamps are UTC ISO-8601 strings.
5. The local JSON store is intended for this coding assessment and a single-process local deployment, not concurrent multi-worker production use.

## Requirements

- Python 3.10+
- Django 4.2 or newer (under 6.0)

Install dependencies:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run the API

From this directory:

```bash
python manage.py runserver
```

Health check: `GET http://127.0.0.1:8000/`

The generic endpoint pattern is `/api/<resource>/<action>/`. Send a JSON request body to actions that accept a request string. Examples:

```bash
# Create a user
curl -X POST http://127.0.0.1:8000/api/users/create_user/ \\
  -H "Content-Type: application/json" \\
  -d '{"name":"alex","display_name":"Alex Lee"}'

# List users
curl http://127.0.0.1:8000/api/users/list_users/
```

Available service methods are the methods defined in the supplied base classes. For example, use `create_team`, `add_users_to_team`, `create_board`, `add_task`, `update_task_status`, and `export_board` as the action segment. `add_task` body example:

```json
{"board_id":"<board UUID>","title":"Prepare demo","description":"Create a short product demo","user_id":"<user UUID>"}
```

Board exports are written to `out/`. Runtime data is written to `db/data.json`; do not include generated database data in the submission archive.

## Testing notes

The service classes can also be used directly in Python, independently of Django:

```python
import json
from implementation import UserService
users = UserService()
created = json.loads(users.create_user(json.dumps({"name":"alex", "display_name":"Alex Lee"})))
print(created["id"])
```

## Run tests

```bash
python -m unittest discover -s tests -v
```
