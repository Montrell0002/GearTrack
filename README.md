# GearTrack — Campus Equipment Checkout & Inventory Management

GearTrack is a Flask + SQLite web application for a campus department or technology center to catalog equipment, record student checkouts, track due dates, process returns, review checkout history, and export inventory data.

## Features
- Create and edit equipment records with unique asset tags.
- Record borrower name/email, checkout date, and due date.
- Prevent an item from being checked out while it has an active checkout.
- Record returns and preserve checkout history.
- Dashboard counts for total, available, and checked-out equipment plus overdue loans.
- Search equipment by name, tag, or category; filter by category and availability.
- Export inventory/current checkout data to CSV.
- JSON endpoint at `/api/equipment`.
- SQLite persistence, input validation, and CSRF checks for form submissions.

## Stack
Python 3.12, Flask, SQLite, HTML, CSS, Gunicorn, Docker, Render.

## Run locally
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000.

## Tests
```bash
pytest -q
```

## Docker
```bash
docker build -t geartrack .
docker run --rm -p 5000:5000 -e SECRET_KEY=change-me geartrack
```
For persistent local container data, mount a host directory at `/data`.

## Render deployment
1. Push this folder to a new GitHub repository.
2. Create a Render Blueprint from that repository and review `render.yaml`.
3. Deploy the Docker web service with its persistent disk.
4. Verify inventory creation, checkout, return, history, filters, CSV export, and data persistence using the public URL.

The included Render configuration uses a paid Starter service because the persistent disk is part of the application design. Confirm current Render pricing before deployment. A free ephemeral container filesystem must not be treated as durable SQLite storage.

## Routes
| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Inventory dashboard |
| GET/POST | `/equipment/new` | Add equipment |
| GET/POST | `/equipment/<id>/edit` | Edit equipment |
| GET/POST | `/checkout/<id>` | Check out available equipment |
| POST | `/return/<checkout_id>` | Record return |
| GET | `/history` | Checkout history |
| GET | `/export.csv` | Export current inventory and loans |
| GET | `/api/equipment` | Equipment JSON endpoint |

## Data model
`equipment`: id, asset_tag, name, category, condition, notes, created_at.
`checkouts`: id, equipment_id (foreign key), borrower_name, borrower_email, checkout_date, due_date, returned_date.

## Security and scope
This is a classroom demonstration, not a production asset-management system. It does not include staff authentication, role-based permissions, or private borrower-data access controls. Do not put real student contact details into a public demo. Add authentication and access controls before using real borrower information.

## Report and presentation
See `Individual_Project_Report.pdf` and `GearTrack_Demo.pptx` in the project package. The report distinguishes implemented features from deployment steps that still require verification.
