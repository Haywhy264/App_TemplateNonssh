# App Creation History — Site Configuration Tool (V6)

This document summarizes how `app_V6nonssh.py` was built, so it can be understood and maintained without the rest of the source repository.

## Goal

The V6 release includes the configuration editor, validation logic, ZIP workflow, and local-folder configuration sync. The app reads and writes files on the machine running Streamlit; it does not connect to other machines over SSH.

## Feature set

### 1. Browser-first configuration workflow
- Streamlit web application served at a local and network URL.
- Run with:

```powershell
python -m streamlit run app_V6nonssh.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
```

- Browser access:
  - `http://localhost:8501`
  - `http://<machine-ip>:8501`

### 2. Template editing with schema locking
- All template CSV files remain schema-locked to the expected column names and order.
- Editing happens through `st.data_editor` in the browser.
- Each page enforces validation rules for integers, floats, booleans, intervals, required text, and IPv4 addresses where required.

### 3. Validation and status UX
- The selector shows file-state labels: `Not uploaded`, `Validated`, `Needs validation`.
- Each template row can be checked against the validation logic in the editor.
- A workaround-ignore toggle suppresses a blocking validation requirement per file while validation still runs in the background.

### 4. ZIP bundle import/export
- Export a full `Config.zip` bundle containing all template CSV files.
- Import a previously generated ZIP bundle to restore the full set of templates.

### 5. Local source and destination folders
- Source folder: reads CSV files from a local directory into the browser session.
- Loaded templates can be opened from the sidebar editor and saved back to that same source folder; only originally loaded CSVs are updated and a timestamped backup is made first.
- Destination folder: writes the active configuration to a local directory, creating it when needed.
- The Streamlit process must have operating-system permission to access the selected paths.
- An enabled-by-default option creates a timestamped `.tar.gz` backup beside the destination before files are overwritten.
- No remote command or service restart is executed.

### 6. Written-file coverage
- Loaded files are stored in memory and merged with active session tables before writing, with edited template data taking precedence over the original imported content.
- Saving back to the source directory updates only files originally loaded from that directory; the separate destination-folder workflow can also write the full template set.
- Unmapped loaded CSVs are preserved when saving the loaded files.

### 7. Local-folder activity and immediate backup
- A compact snapshot shows the last source and destination directory paths and operation times.
- The operator can download an immediate ZIP backup of the last loaded configuration folder from the source panel.
- Full `Config.zip` import/export remains available in the ZIP hub.

### 8. Device profiles
- Create a named device profile by uploading both Plant_Tag and Plant_Node CSVs. A sidebar button opens the profile editor for changes to either table.
- Apply both tables together from the sidebar by appending or replacing rows. Single-template profiles can still be created, edited, and applied. Normal template validation applies.
- Profiles persist as JSON files in the app's `device_profiles` directory and are shared by users of the same app instance.

## Implementation history

### Phase 1: Preserve base functionality
- Kept the CSV template engine, validation framework, and ZIP bundle tooling from earlier versions.

### Phase 2: Browser experience and version refinement
- Updated version label and app branding to V6.
- Added clearer template status labels and layout improvements.
- Kept the session-level validation workflow visible and understandable.

### Phase 3: Deployment-completeness fix
- Identified that pulled files were not always merged into the effective push payload.
- Implemented a merge layer for the last pulled CSV payload and in-memory template dictionaries.
- Added a regression test to lock the behavior in place.

## Validation performed during development
- Syntax and import checks on the app module.
- A focused regression test for the push behavior — result: `1 passed`.

## Dependencies

| Package    | Purpose                                  |
|------------|-------------------------------------------|
| streamlit  | Web UI framework                          |
| pandas     | CSV/table manipulation                    |

See `requirements.txt` in this folder for pinned minimum versions.
