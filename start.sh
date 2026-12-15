#!/usr/bin/env bash
# macOS / Linux: sets up on first run, then starts backend and frontend together.
set -e
cd "$(dirname "$0")"
PY=backend/.venv/bin/python

[ -x "$PY" ] || python3.12 -m venv backend/.venv
"$PY" -m pip install -q -r backend/requirements.txt
"$PY" scripts/prepare_env.py

(
  cd backend
  ../"$PY" manage.py makemigrations staff_calendar itops
  ../"$PY" manage.py migrate
  ../"$PY" manage.py backfill_allocations
  if [ ! -f .admin-created ]; then
    echo "Create your admin login now:"
    ../"$PY" manage.py createsuperuser && touch .admin-created
  fi
)

[ -d frontend/node_modules/next ] || (cd frontend && npm install)

trap 'kill 0' EXIT INT TERM
(cd backend && ../"$PY" manage.py runserver) &
(cd frontend && npm run dev) &
echo "Open http://localhost:8000/admin/ to sign in, then http://localhost:3000/admin/calendar"
wait
