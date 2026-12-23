# Staff Calendar

A Django + Next.js staff calendar application with integrated IT Operations.

## Features

- Staff calendar, events, and activity logs
- Session-authenticated Django administration
- IT Operations dashboard
- Asset allocation and return history
- Breakage/incident workflows
- Staff and IT ticket management
- Spreadsheet asset import

## Technology

- Backend: Django 5, Django REST Framework, SQLite
- Frontend: Next.js 16, React 19, TypeScript
- Authentication: Django session authentication

## Requirements

- Python 3.12
- Node.js 20.9 or newer
- npm

## Start the application

On Windows, run:

```bat
start.bat
```

This prepares the environment, installs dependencies, applies migrations, starts Django and Next.js, and opens the application.

For macOS or Linux:

```sh
./start.sh
```

For the first run, create a Django superuser when prompted.

`start.bat` is a setup convenience, not a requirement for starting the backend. After it has initialized the environment, start Django alone from the repository root with:

```powershell
.\backend\.venv\Scripts\python.exe .\backend\manage.py runserver
```

To start the frontend as well, open a second terminal and run `npm run dev` from `frontend`.

## URLs

- Calendar: http://localhost:3000/admin/calendar
- IT Operations: http://localhost:3000/it
- IT Tickets: http://localhost:3000/it/tickets
- Django admin: http://localhost:8000/admin/

Sign in through Django admin before using the staff or IT pages.

## IT Operations

The `/it` workspace contains:

- Overview and inventory
- Ticket queue
- Asset lifecycle and allocation actions
- People and offboarding
- Allocation and breakage history

IT staff must have Django `is_staff=True`. Staff can create and view their own tickets; IT staff can claim, resolve, and reopen tickets.

Asset status and holder changes should be performed in `/it`, because these actions create allocation and incident history. The Django admin should be used for record maintenance rather than direct holder/status edits.

## Asset spreadsheet import

Place the spreadsheet in the project root, then preview and import it:

```bat
.\backend\.venv\Scripts\python.exe .\backend\manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx" --dry-run
.\backend\.venv\Scripts\python.exe .\backend\manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx"
```

On macOS or Linux:

```sh
backend/.venv/bin/python backend/manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx" --dry-run
backend/.venv/bin/python backend/manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx"
```

## Development checks

Backend:

```bat
.\backend\.venv\Scripts\python.exe .\backend\manage.py makemigrations --check --dry-run
.\backend\.venv\Scripts\python.exe .\backend\manage.py test itops apps.staff_calendar
```

Frontend:

```bat
cd frontend
npm.cmd run typecheck
npm.cmd run build
```
