# Deploying QuantMath

Free setup: **GitHub** (code) → **Render** (runs the site) + **Neon** (PostgreSQL database).
Optional: **Brevo** (password-reset emails) and **Google** (sign in with Google).

Render's free web service sleeps after 15 minutes without visitors; the first visit after that takes
about a minute. Render's free Postgres expires after 30 days, which is why the database is on Neon
(its free plan doesn't expire).

---

## 0. Update your Mac first

```bash
cd ~/Projects/quantmath && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver
```
Log in at http://127.0.0.1:8000/accounts/login/ (username **or** email works). Then push:

```bash
git add -A && git commit -m "Phase 5: production ready" && git push
```

## 1. Database: Neon

1. Sign up at **neon.com** (GitHub login is fine) and create a project called `quantmath`.
   Pick the region closest to your users (e.g. AWS Asia Pacific, Singapore for India).
2. Open **Connect** and copy the connection string. Use the **direct** one (host without `-pooler`). It looks like
   `postgresql://neondb_owner:XXXX@ep-something.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`
3. Keep it secret: it's your database password.

## 2. Web service: Render

1. Sign up at **render.com** with GitHub and allow access to the `quantmath` repository.
2. **New → Blueprint** → pick the repo. Render reads `render.yaml` and creates a free web service.
3. It asks for the values marked `sync: false`:
   - `DATABASE_URL`: the Neon string from step 1
   - `EMAIL_API`, `EMAIL_API_KEY`, `DEFAULT_FROM_EMAIL`: leave empty for now (step 4)
   - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`: leave empty for now (step 5)
   `SECRET_KEY` is generated for you; `DEBUG` is already `False`.
4. **Apply**. The first build installs packages, runs `collectstatic` and `migrate` (see `build.sh`), then starts gunicorn.
5. Open the URL Render shows, e.g. `https://quantmath.onrender.com`. Sign up. You're live.

*(Without the Blueprint: New → Web Service → repo → Runtime Python, Build command `./build.sh`,
Start command `gunicorn config.wsgi:application --workers 2 --timeout 60`, Instance type Free,
then add the environment variables above plus `SECRET_KEY` (any long random string) and `DEBUG=False`.)*

### Admin account for the live site
Free Render services have no shell, so create it from your Mac against the Neon database:
```bash
DATABASE_URL="postgresql://...your neon string..." python manage.py createsuperuser
```
Then log in at `https://<your-site>/admin/`.

## 3. Updating the site

Every `git push` to `main` redeploys automatically; migrations run during the build.

## 4. Password-reset emails: Brevo (optional but recommended)

Render's free plan blocks outgoing SMTP, so QuantMath sends email through Brevo's HTTPS API.

1. Sign up at **brevo.com** → **Senders & IPs → Senders → Add a sender** with an address you own, and verify it.
2. **SMTP & API → API keys → Generate a new API key**.
3. In Render → your service → **Environment**, set:
   - `EMAIL_API` = `brevo`
   - `EMAIL_API_KEY` = the key
   - `DEFAULT_FROM_EMAIL` = `QuantMath <the-address-you-verified>`
4. Save (Render redeploys), then test **Forgot your password?** on the login page.
5. Once emails arrive reliably, you can add `ACCOUNT_EMAIL_VERIFICATION` = `mandatory` so new users must confirm their email.

(Resend also works: `EMAIL_API=resend`, but it needs your own domain to email other people.)

## 5. Sign in with Google (optional)

1. Go to **console.cloud.google.com** → create a project `QuantMath`.
2. **APIs & Services → OAuth consent screen**: External; app name QuantMath; your support email;
   privacy policy URL `https://<your-site>/privacy/` (fill in the placeholders on that page first).
3. **Credentials → Create credentials → OAuth client ID → Web application**. Authorised redirect URIs:
   - `https://<your-site>/accounts/google/login/callback/`
   - `http://127.0.0.1:8000/accounts/google/login/callback/` (for testing on your Mac)
4. Copy the client ID and secret into Render as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.
   A **Google** button appears on the login and sign-up pages automatically.
5. While the consent screen is in *Testing*, only test users you add can sign in. **Publish** it when you're ready for everyone.

To try Google sign-in locally, put the same two values in your `.env`.

## 6. Custom domain (optional)

Render → Settings → **Custom Domains** → add e.g. `quantmath.in` and follow the DNS instructions.
Then add environment variables `ALLOWED_HOSTS=quantmath.in` and `CSRF_TRUSTED_ORIGINS=https://quantmath.in`,
and update the Google redirect URI.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Bad Request (400)` | The hostname isn't allowed: add it to `ALLOWED_HOSTS`. |
| `CSRF verification failed` on a custom domain | Add `https://your-domain` to `CSRF_TRUSTED_ORIGINS`. |
| Build fails on `SECRET_KEY must be set` | Add `SECRET_KEY` in Render → Environment. |
| Site down / 500 | Render → your service → **Logs** shows the Python error. |
| First load takes ~1 minute | Normal on the free plan (the service was asleep). The $7/month Starter instance stays awake. |
| Password reset email never arrives | Check `EMAIL_API*` values and that the Brevo sender is verified; Render logs show `Email send failed` details. |
