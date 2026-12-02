# Stockroom - Inventory & Order Management

A Django portfolio project for tracking products, suppliers, stock movements, customer orders, low-stock alerts, and reports. Uses SQLite so it can run locally without installing a database server.

## Features

- Product catalog with SKU, categories, unit price, supplier, quantity, and reorder level.
- Supplier directory.
- Receive stock with an auditable movement record.
- Create orders from one or more SKU/quantity lines. Stock deductions and order item creation happen in one database transaction.
- Cancel pending orders to restore stock and record returns.
- Dashboard for low-stock alerts, pending orders, and recent movement history.
- Reports for restocking and orders; downloadable CSV stock movement log.
- Django authentication and role groups: Inventory Manager, Inventory Staff, Sales Staff.
- Django admin for user/group management and data inspection.
- Workflow tests cover stock deduction, insufficient stock protection, and low-stock display.

## Run on Windows

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py setup_roles
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in with the superuser you created. Use `/admin/` to create users and add them to one of the groups. Managers can manage products, suppliers, and cancel orders. Inventory Staff can manage products and stock receipts. Sales Staff can create orders.

## Create a non-admin user

In Django admin, add a user, set a password, then add the user to **Inventory Manager**, **Inventory Staff**, or **Sales Staff**. A superuser can access all app actions.

## Run checks

```powershell
python manage.py check
python manage.py test
```

## Important

This is a local portfolio/demo setup. Before public deployment, set a private `SECRET_KEY`, turn off `DEBUG`, configure allowed hosts, use HTTPS, and move to a managed database. This starter app intentionally does not send email alerts; low-stock items are surfaced on the dashboard and reports.


## Host on Render

The repository includes `render.yaml` for a Django web service on Render with an external Neon PostgreSQL database. Create a free Neon Postgres project, then connect this repository to Render as a Blueprint. During setup, provide Neon’s connection URL as `DATABASE_URL`; it is not stored in this repository. The build installs dependencies, collects static files, applies migrations, creates the access groups, and loads sample inventory. Create the first production administrator from the Render Shell with `python manage.py createsuperuser`; do not reuse the local demo password.

The free Render web service can spin down when idle. Neon’s free plan has no 30-day database deletion timer; its compute sleeps when idle and the free plan has monthly usage limits. Keep a copy of important data and monitor Neon’s quota.

