# LifeSaver Blood Availability Management System (Student Prototype)

## Features
- Home page styled close to the supplied screenshot.
- Blood group, required units, and area selection.
- Results sorted by approximate distance from the selected area (default: L.R. Tiwari College / Mira Road).
- Google Maps directions link for each matching facility.
- Left menu with all 10 hospitals and an About LifeSaver abstract.
- Hospital-specific staff login and dashboard.
- Stock changes saved to SQLite and reflected in public search.
- Each hospital account can update only its own inventory.

## Important
This is a student demo. Hospital stock is not connected to official hospital systems. Initially stock is zero; staff accounts may enter sample values for the presentation. Do not describe the demo quantities as verified/live hospital stock. Contact facilities to confirm availability. Hospital addresses/map coordinates are approximate and should be verified.

## Windows / VS Code setup
1. Extract the project ZIP to `C:\LifeSaver`.
2. Open that folder in VS Code.
3. In VS Code Terminal (PowerShell), run:
   ```powershell
   cd C:\LifeSaver
   & "C:\Users\Koushik Saw\AppData\Local\Programs\Python\Python313\python.exe" -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install Flask
   python app.py
   ```
   If your Python 3.13 path differs, use your installed Python executable. You have previously set up this venv, so normally just activate and run.
4. Open `http://127.0.0.1:5000` in your browser.
5. Stop the server with `Ctrl+C`.

## Demo accounts
Select the matching hospital on the login page:
- Hospital 1: username `admin1`, password `admin1`
- Hospital 2: username `admin2`, password `admin2`
- ...
- Hospital 10: username `admin10`, password `admin10`

The app hashes passwords in the database. For a public deployment, change the secret key and replace demo credentials with individually issued strong passwords.

## Reset demo database
Stop Flask, then delete `lifesaver.db` from this project folder. Run `python app.py` again to recreate the database and 10 demo accounts.


## Publish online for your college presentation (Render)
1. Create a GitHub account (if needed) and create a **private** repository named `LifeSaver`.
2. Upload the project files/folders from this ZIP to the repository root (do not upload the `venv` folder or `lifesaver.db`).
3. Create a Render account at https://render.com and connect GitHub.
4. Render Dashboard → New → Web Service → choose your LifeSaver repository.
5. Use:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
   - Instance: Free for a temporary college demo (availability and limits may change).
6. Deploy. Render will provide a public `https://your-service-name.onrender.com` link you can share with your teacher/class.

### Online demo database warning
The current version uses SQLite (`lifesaver.db`). Render's free web service has an ephemeral filesystem, so SQLite changes can be lost when the service restarts, spins down, or redeploys. Free services can also sleep after inactivity and take about a minute to wake. For a longer-term live website, migrate the app to persistent PostgreSQL or use a hosting plan/storage that preserves the database. Do not put real patient details or real blood-bank data into this student demo.
