# Sign in to Eventora

Start the backend and frontend using the [local setup instructions](../README.md#run-locally). Open the URL printed by Vite, usually http://localhost:5173.

## Regular user

1. On the login page, select **Create an account**.
2. Enter your name, email and a password of 8–128 characters. Confirm the password and select **Create account**.
3. On the login page, enter the same email and password and select **Log in**.
4. Use **Discover Events** to find tickets and **My Bookings** to manage reservations.

## Administrator

Open a separate PowerShell terminal from the repository root after applying the database migrations:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.create_admin
```

1. Enter the administrator's name, an email address that has never been registered in this database, and a password of 8–128 characters. Password input is hidden.
2. If the backend uses a custom `DATABASE_URL`, set the same value in the CLI terminal before running the command.
3. Log out of any regular account, then open [Admin Login](http://localhost:5173/admin/login) and sign in with the administrator email and password.
4. Select **Admin Dashboard** to create or edit events, add seats or delete eligible events.

Public registration creates regular users. For a local walkthrough, create separate user and administrator accounts with different email addresses.

## Optional local demo autofill

Create the two accounts in the local database first. In the ignored file *frontend/.env.development.local*, set VITE_DEMO_USER_EMAIL and VITE_DEMO_USER_PASSWORD for the regular account, and VITE_DEMO_ADMIN_EMAIL and VITE_DEMO_ADMIN_PASSWORD for the admin account. Use one KEY=value entry per line and restart Vite.

On the appropriate login page, select **Use demo user account** or **Use demo administrator account**, then select **Log in**. The buttons appear in development when the corresponding credentials are configured. Keep the local file private.
