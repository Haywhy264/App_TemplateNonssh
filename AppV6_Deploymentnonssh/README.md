# Site Configuration Tool (V6) — Deployment Package

Self-contained package for running the Site Configuration Tool on another machine.

## Contents

- `app_V6nonssh.py` — the Streamlit application
- `assets/Gridbeyond logo.jpg` — logo used by the app header
- `requirements.txt` — Python package dependencies
- `run_app.bat` — one-step launcher (creates a venv, installs dependencies, starts the app)
- `APP_CREATION.md` — history of how the app was built (V1 → V6) and its current feature scope

## Requirements

- Python 3.10+ (built and tested with Python 3.13.3)
- `streamlit` and `pandas` (installed from `requirements.txt`)
- `run_app.bat` is a Windows-only convenience launcher; Linux users can follow the manual setup below

## Quick start

1. Copy this entire `AppV6_Deploymentnonssh` folder to the target machine.
2. On Linux, run:

   ```bash
   cd AppV6_Deploymentnonssh
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python -m streamlit run app_V6nonssh.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
   ```

   On Windows, double-click `run_app.bat`, or use the Windows commands below:

   ```powershell
   cd AppV6_Deploymentnonssh
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m streamlit run app_V6nonssh.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
   ```

3. Open the app in a browser:
   - `http://localhost:8501`
   - `http://<machine-ip>:8501` (for access from another device on the network)

## Device profiles

- Under **Device Profiles** in the sidebar, select **Create or Edit Profiles**.
- Choose **Create a profile from Plant CSV uploads**, enter a name, upload both `Plant_Tag.csv` and `Plant_Node.csv`, and select **Create Profile**. The CSV headers must match their respective templates.
- Each saved profile has a sidebar button: select its name to open its edit page. Edit either table and select **Save Profile**.
- To use a profile, select it in the sidebar, choose **Append rows** or **Replace rows**, and select **Apply Profile**. Both Plant tables are updated together, and the first opens in the editor. Use **Undo Profile Application** in the sidebar to restore the tables and validation state from before the latest profile application. Applying changes the current session, not CSVs on disk; save or export the configuration separately.
- Single-template profiles remain available: choose **Create a single-template profile** to enter or capture rows. Previously saved single-template profiles can still be edited and applied.
- Profiles can be edited or deleted from the profile manager. Validation still applies to template rows after a profile is applied; invalid values must be corrected unless validation is explicitly bypassed.
- Profiles are stored as JSON files in `device_profiles` beside the app and persist across sessions. Back up or copy this folder when moving the app. The Streamlit process needs permission to write there.
- Profiles are shared by everyone using the same app instance. The supplied network launcher listens on all interfaces and does not provide application authentication; restrict access to trusted users and networks.

## Notes

- No other files from the source repository are required — this folder is self-sufficient.
- The Local Folder Sync page reads and writes directories on the machine running Streamlit; it does not use SSH/SFTP or execute remote commands.
- Enter paths that the Streamlit process can access. On Linux, grant the account running the app read permission for source folders and write permission for destination folders.
- To edit files in a source folder, load it, choose a template from the sidebar’s **Quick Switch to Editor**, make your changes, then return to **Local Folder Sync** and select **Save Edited Templates Back to Loaded Folder**. This updates only the CSVs loaded from that folder; a timestamped backup is created first.
- Destination backup remains enabled by default and creates a timestamped `.tar.gz` archive beside the destination folder before writing CSV files. The pulled-config ZIP backup and `Config.zip` import/export are also retained.
- CSV templates and any exported `Config.zip` bundles are created at runtime and are not bundled here.
