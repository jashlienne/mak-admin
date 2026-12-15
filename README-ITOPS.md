# IT Ops module

## Run it in this project
The Django app, API route, database migration, and Next.js pages are integrated here.
From the project root, run `start.bat` to start both apps and apply migrations. Then sign in
at `http://localhost:8000/admin/` and visit:

- `http://localhost:3000/it/tickets` to report and track tickets
- `http://localhost:3000/it/overview` to review assigned assets, search staff, and update ticket status
- `http://localhost:8000/admin/` to add or assign assets and review all tickets

The calendar header also links to both IT Operations pages.
The API is mounted at `/api/it/` and uses the existing Django session login. Accounts that
need the all-staff overview or ticket management must have Django `is_staff=True`.

## Pages
- `/it/tickets`: staff see their own tickets and report new ones (you see all)
- `/it/overview`: your view of everyone's assets and unresolved tickets
- Add and assign assets in Django admin (`/admin`). Admin also shows resolved tickets.

## Check with your SWE
- Auth: this assumes Django session login. If the system uses JWT, change `lib/itops.js`.
- `is_staff`: if other people already have it, they'd see everything. Use an "IT Admin" group instead.
- Ticketing: if the system already has a ticket model, extend that one instead of adding a second.

## Import the existing spreadsheet (one time)
The workbook is expected at the project root. From the project root, preview the import and then
run it once:

    backend\.venv\Scripts\python.exe backend\manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx" --dry-run
    backend\.venv\Scripts\python.exe backend\manage.py import_assets "EMPLOYEES ASSIGNED ASSET.xlsx"

`openpyxl` is pinned in `backend/requirements.txt`. The importer creates users for unmatched
employees with unusable passwords; an admin must set passwords if they need to sign in.
Re-running it overwrites asset holders and issue dates with the workbook's values.
