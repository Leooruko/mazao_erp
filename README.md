# Mazao Capital demo ERP

A slim copy of the live loan-management ERP for the fictional **Mazao Capital** demo.
It keeps only what the web app and the AI backend use, with the live code for each:

| Endpoint | Used by | Source |
|---|---|---|
| `health/environment/`, `app/environment/` | web app start-up check | same response shape as live |
| `auth/get_code/`, `auth/authenticate/` | web app sign-in (email + code) | live `authentication` app |
| `auth/profile/`, `auth/logout/` | web app session, AI backend token check | live `authentication` app |
| `powerbi/embed-token/` | dashboard embed with row-level security | live `powerbi` app |

Differences from live:
- Database: the Supabase demo database through the `mazao_erp` login, which can write only
  Django's sign-in tables and read staff/roles/branches/regions.
- Sign-in codes are never emailed; every account uses `DEMO_LOGIN_CODE` (default `246810`).
- Email domain `@mazao.demo`; no loan-feed sync, SMS, payments, Celery or Business Central.
- Plain DRF token authentication (no adoption of tokens from another ERP).

## Demo accounts

| Sign in as | Role | Sees |
|---|---|---|
| `amani.wanjiru@mazao.demo` | General Manager | all regions |
| `lilian.langat@mazao.demo` | Regional Manager | Central region |
| `patience.opiyo@mazao.demo` | Branch Manager | Kerugoya branch |

Code: `246810`. Change the list with `DEMO_ADMIN_USERNAMES` and re-run `python manage.py seed_demo_users`.

## Set up (once)
1. Create the database login: in `mazao_ai_demo\mazao_demo_db`, double-click `create_erp_role.cmd`
   and choose a password for `mazao_erp`.
2. Double-click `setup_demo.cmd`. The first run creates `.env`: fill in `DJANGO_SECRET_KEY`
   (any long random string) and `MAZAO_DB_PASSWORD` (the mazao_erp password), then run it again.

## Run
Double-click `run_demo.cmd`, then check http://localhost:8002/health/environment/.
The demo AI backend expects the ERP here (`ERP_BASE_URL=http://localhost:8002`).

Until the Mazao Power BI report is published and the `POWERBI_*` settings are filled in,
`powerbi/embed-token/` answers 503 and the web app shows a placeholder.
