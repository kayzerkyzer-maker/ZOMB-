# ZOMBI Supabase web panel

`dashboard.html` is a responsive animated public-profile lookup UI. It reads only rows
from your Supabase project's `public.public_profiles` table. It does not log in to
TikTok/Instagram/game accounts or bypass their privacy controls.

## Setup

1. Create a Supabase project.
2. In SQL Editor, run `supabase_setup.sql`.
3. Use **Project URL** and the **publishable key** (or legacy anon public key) from
   Project Settings → API Keys. Never put a `service_role` or secret key in this page.
4. Serve the folder locally, for example:

   ```bash
   python -m http.server 8000
   ```

5. Open `http://127.0.0.1:8000/dashboard.html`, select **Supabase bağlantısını ayarla**,
   enter the project URL and public key, and connect.

The supplied `https://supabase.com/dashboard/account/me` address is the account dashboard,
not the project's API URL. Each project URL looks like `https://<project-ref>.supabase.co`.

## Add a consented profile record

Insert records through the Supabase dashboard after confirming that the profile owner
has agreed to public display. Example (replace values with authorized data):

```sql
insert into public.public_profiles
  (platform, username, display_name, profile_id, stats, public_url, consent_confirmed)
values
  ('roblox', 'ExampleUser', 'Example', '123456', '{"friends": 120, "public_badges": 8}',
   'https://www.roblox.com/users/123456/profile', true);
```

The browser key can only read rows where `consent_confirmed = true`; it cannot write or
delete rows. The app shows only data already stored in your project. Live social/game
account lookups require the platform's official API and the account owner's authorization.
