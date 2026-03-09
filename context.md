# AIxBlock Project Context and Bring-Up Notes

## 1. Document Scope

This document captures:

- What this workspace contains.
- How the local demo stack is expected to run.
- The concrete issues encountered while bringing the stack up.
- The code and runtime changes applied to make the demo stable.
- A repeatable runbook for future restarts.

Date context:

- Main troubleshooting and fixes were applied around `2026-02-12` to `2026-02-13` local runtime logs.

Important scope note:

- This workspace contains multiple large subprojects.
- The active demo path that was stabilized is:
  - `Platform-main` (Django + React UI + editors)
  - `ML-Backend-main/yolo` (AIxBlock ML backend on port `9092`)

---

## 2. Workspace Topology

Top-level entries in `f:\Taigaon_full_copy`:

- `Platform-main` - Main annotation platform backend and frontend.
- `ML-Backend-main` - Collection of ML backends; `yolo` used for this demo.
- `SDK-main` - SDK-level projects (not needed for this local demo run).
- `demo-repository-main` - Separate demo repository.
- `Readme.md` - High-level generated feature spec.
- Demo JSON files:
  - `demo_autolabel_import.json`
  - `demo_autolabel_import_fixed.json`
  - `demo_autolabel_import_quick.json`

Key folders inside `Platform-main`:

- `aixblock_labeltool` - Django app code.
- `frontend` - Main React UI bundle (`/ui`).
- `general-editor` - LSF editor bundle (`/frontend` JS/CSS).
- `react-image-annotate` - Optional RIA editor.
- `three-dimensional-editor` - Optional 3D editor.
- `tool-llm-editor` - Optional LLM editor.
- `.venv-platform` - Python env used to run backend and worker.

Key files in `ML-Backend-main/yolo`:

- `_wsgi.py` - Flask app init via `aixblock_ml.api`.
- `run_local_9092.py` - local launcher used for demo.
- `model.py` - model class and actions.
- `.venv-yolo` - Python env for ML service.

---

## 3. Runtime Architecture for the Demo

### 3.1 Services

1. Django backend (`Platform-main`):
- Serves API and pages at `http://127.0.0.1:8090`.
- Health endpoint: `/health`.

2. Django worker (`Platform-main`):
- Processes queued/background tasks.

3. ML backend (`ML-Backend-main/yolo`):
- Serves webhook/model API at `http://127.0.0.1:9092`.
- Health endpoint: `/health`.

### 3.2 Frontend/editor asset mapping

In `Platform-main/aixblock_labeltool/templates/base.html`:

- Main UI loads from `/ui/static/...` (built from `Platform-main/frontend/build`).
- LSF editor loads from:
  - `/frontend/js/main.js`
  - `/frontend/css/main.css`
- Optional editors (RIA/TDE/LLM) only injected if versions are present.

### 3.3 Data/autolabel flow (demo path)

1. Import tasks (JSON) into project.
2. Open tasks in Data Manager UI.
3. Annotation editor (LSF) loads.
4. Platform calls ML backend via webhook/action flows.
5. Predictions are applied in editor when configured.

---

## 4. Issues Seen and What Was Changed

This section is the exact "what changed to get running" history.

## 4.1 Task import JSON parse failure

Symptom:

- `Failed to parse input file ... Expected object or value`
- `ujson.JSONDecodeError`

Cause:

- Import file content/encoding was invalid for parser expectations at upload time.

Action:

- Generated/kept valid task-list JSON files with structure:
  - top-level array
  - each item includes `data` and `image` URL

Files:

- `demo_autolabel_import.json`
- `demo_autolabel_import_fixed.json`
- `demo_autolabel_import_quick.json`

Status:

- Format is valid for task import.

---

## 4.2 Broken optional editor assets and static 404 behavior

Symptom:

- Repeated `404` attempts for `/static/js/main.js` and `/static/css/main.css` for optional editors.

Cause:

- Optional editor manifests existed, but corresponding built assets were absent.
- Frontend settings were attempting to reference absent bundles.

Action:

- Keep optional editor injection resilient by checking manifest file paths before returning JS/CSS URLs.

File:

- `Platform-main/aixblock_labeltool/core/utils/common.py`

Change summary:

- `_manifest_asset_if_exists(...)` now verifies the resolved asset path exists.
- Missing optional assets are skipped gracefully.
- Log severity for missing optional assets was reduced to info to avoid noisy warning spam.

Status:

- Non-built optional editors do not block platform startup.

---

## 4.3 "Failed to load library" editor stall

Symptom:

- Task page stuck on editor loading with "Failed to load library."

Cause:

- `useLibraryHook` had edge-case behavior:
  - Could mark failure even when no optional assets were configured.
  - Did not robustly handle async cancellation and load failures.
  - Could produce unstable state on repeated mount/unmount.

Action:

- Reworked hook behavior and asset loader logic.

File:

- `Platform-main/frontend/src/hooks/editor/useLibraryHook.ts`

Change summary:

- Added explicit error normalization (`getErrorMessage`).
- Added URL normalization for reliable duplicate detection.
- Added `loadScript`/`loadStyle` helpers with:
  - existing tag reuse
  - load/error listeners
  - resolved/rejected promises
- Added early return when no scripts/styles are configured.
- Added cancellation guard (`isCancelled`) for async lifecycle safety.
- Ensured loading/error flags settle correctly in `then/catch/finally`.

Status:

- Editor library loading is stable and no false-fail state from empty optional assets.

---

## 4.4 Debounced effect cleanup leak risk

Symptom:

- Potential stale async behavior from debounced effect callback cleanup not being invoked.

Cause:

- `useDebouncedEffect` did not apply returned cleanup callback from delayed effect.

Action:

- Added cleanup capture and execution.

File:

- `Platform-main/frontend/src/hooks/useDebouncedEffect.ts`

Change summary:

- Store returned cleanup from `effect()`.
- Run cleanup on unmount/dependency change.

Status:

- Better lifecycle safety for hooks using delayed effects.

---

## 4.5 Data manager action loader noise

Symptom:

- Repeated log line:
  - `No module named 'data_manager.actions.__pycache_'`

Cause:

- Action module scanner iterated non-action entries like `__pycache__`.

Action:

- Hardened action directory scanner.

File:

- `Platform-main/aixblock_labeltool/data_manager/actions/__init__.py`

Change summary:

- Skip `__pycache__`, hidden files, non-`.py` files, and invalid module names.

Status:

- Noise reduced; action registration cleaner.

---

## 4.6 ML webhook `KeyError: 'webhook'`

Symptom:

- `/webhook` on ML backend returned 500 due missing `webhook` key.

Cause:

- Endpoint expected a key that some callers did not send.

Current behavior observed in installed package:

- In `ML-Backend-main/yolo/.venv-yolo/Lib/site-packages/aixblock_ml/api.py`:
  - event extraction is tolerant:
    - `data.pop('webhook', None) or data.pop('event', None) or data.get('action')`
  - returns `200` with `{"status":"ignored","reason":"missing webhook event"}` when absent.

Status:

- No current 500 for missing webhook event.

---

## 4.7 Gradio schema TypeError in old logs

Symptom in historical logs:

- `TypeError: argument of type 'bool' is not iterable`
- stack in `gradio_client.utils.json_schema_to_python_type`

Observation:

- This appeared in prior `yolo_stderr.log` history related to Gradio API info route generation.
- Current `run9092` runtime logs are clean for health and webhook flow.

Status:

- Non-blocking for current annotation + webhook demo flow.

---

## 4.8 Process duplication and unstable terminal state

Symptom:

- Multiple duplicate processes for runserver/worker/ml backend.
- User saw confusing terminal states.

Cause:

- Repeated starts without clean shutdown created duplicate parent/child python processes.

Action:

- Standardized clean restart:
  - kill all matching `runserver`, `worker`, `run_local_9092.py`
  - relaunch one instance of each
  - verify ports and health endpoints after each restart

Status:

- Clean restart process documented below.

---

## 4.9 Backend DB mismatch on restart

Symptom:

- Django startup failed with `psycopg2.OperationalError` to `localhost:5432`.

Cause:

- Default settings module resolves `DJANGO_DB` to PostgreSQL unless explicitly set.

Action:

- For local demo run, launch backend/worker with:
  - `DJANGO_DB=sqlite`
  - `PYTHONPATH=F:\Taigaon_full_copy\Platform-main`

Status:

- Backend health stable at `8090`.

---

## 4.10 ML launcher reloader behavior

Symptom:

- Launcher appeared to spawn extra python process.

Action:

- Explicitly disabled reloader/debug in local ML runner.

File:

- `ML-Backend-main/yolo/run_local_9092.py`

Change:

- `app.run(host='0.0.0.0', port=9092, debug=False, use_reloader=False)`

Status:

- Stable listener on `9092` for demo use.

---

## 5. Build and Dependency Actions Performed

### 5.1 Frontend build and deps

In `Platform-main/frontend`:

- Installed dependencies:
  - `npm install --legacy-peer-deps`
- Built production UI:
  - `npm run build`

Result:

- UI assets available and served from:
  - `/ui/static/js/main.993c674b.js`
  - `/ui/static/css/main.7bd0f851.css`

### 5.2 Editor assets

LSF editor assets confirmed available:

- `/frontend/js/main.js`
- `/frontend/css/main.css`

Optional editor assets (RIA/TDE/LLM) remain optional and non-blocking if not built.

---

## 6. Current Stable Run State

At last verification:

- `http://127.0.0.1:8090/health` -> `200`, `{"status":"UP"}`
- `http://127.0.0.1:9092/health` -> `200`, `{"status":"UP", ...}`
- Data manager and task APIs returning successful responses.
- UI JS/CSS resources loading successfully.

Log files used:

- Backend:
  - `Platform-main/runserver.stdout.log`
  - `Platform-main/runserver.stderr.log`
- Worker:
  - `Platform-main/worker.stdout.log`
  - `Platform-main/worker.stderr.log`
- ML backend:
  - `ML-Backend-main/yolo/run9092.stdout.log`
  - `ML-Backend-main/yolo/run9092.stderr.log`

---

## 7. Clean Restart Runbook (Terminal-Only)

Use this exact flow from workspace root if needed.

### 7.1 Stop old processes

```powershell
$targets = Get-CimInstance Win32_Process | Where-Object {
  $_.Name -eq 'python.exe' -and (
    $_.CommandLine -match 'aixblock_labeltool\\manage.py runserver 127.0.0.1:8090' -or
    $_.CommandLine -match 'aixblock_labeltool\\manage.py worker' -or
    $_.CommandLine -match 'run_local_9092.py'
  )
}
$targets | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### 7.2 Start backend

```powershell
cd F:\Taigaon_full_copy\Platform-main
$env:PYTHONPATH='F:\Taigaon_full_copy\Platform-main'
$env:DJANGO_DB='sqlite'
.\.venv-platform\Scripts\python.exe aixblock_labeltool\manage.py runserver 127.0.0.1:8090 --noreload
```

### 7.3 Start worker

```powershell
cd F:\Taigaon_full_copy\Platform-main
$env:PYTHONPATH='F:\Taigaon_full_copy\Platform-main'
$env:DJANGO_DB='sqlite'
.\.venv-platform\Scripts\python.exe aixblock_labeltool\manage.py worker --rate_limit=0
```

### 7.4 Start ML backend

```powershell
cd F:\Taigaon_full_copy\ML-Backend-main\yolo
.\.venv-yolo\Scripts\python.exe run_local_9092.py
```

### 7.5 Verify

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8090/health
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9092/health
```

---

## 8. Demo Data Import Notes

Known-good task import files in workspace:

- `demo_autolabel_import.json`
- `demo_autolabel_import_fixed.json`
- `demo_autolabel_import_quick.json`

Expected schema:

- Top-level JSON array.
- Each object:
  - `data.image` string URL
  - optional `external_id`

Example:

```json
[
  {
    "data": {
      "image": "https://ultralytics.com/images/bus.jpg"
    },
    "external_id": "demo-001"
  }
]
```

---

## 9. Cloud Storage Error Context (403)

Observed error pattern:

- Service account lacks `storage.buckets.get` on target GCS bucket.

Fix outside codebase:

- Grant bucket-level IAM to the service account used by the app.
- Required role set must include bucket metadata read permission.

This is IAM/configuration, not an application code defect.

---

## 10. Security Follow-Ups (Critical)

The service account JSON private key was exposed during troubleshooting context exchange.

Required immediate action:

1. Revoke/delete exposed key in Google Cloud IAM.
2. Create a replacement key (or use safer auth method if policy allows).
3. Update local secret reference to the new key.

Do not commit credential JSON files to source control.

---

## 11. Known Non-Blocking Warnings

These do not currently block demo flow:

- `pkg_resources is deprecated` warning from Python dependencies.
- `pydub` ffmpeg warning (unless audio transforms are needed).
- `404 /static/images/no-image.jpg` and similar missing optional static references.
- Occasional "Broken pipe" log lines from interrupted browser/probe requests.

---

## 12. Change Inventory (Files Modified)

Code modifications applied for bring-up stability:

1. `Platform-main/frontend/src/hooks/editor/useLibraryHook.ts`
2. `Platform-main/frontend/src/hooks/useDebouncedEffect.ts`
3. `Platform-main/aixblock_labeltool/data_manager/actions/__init__.py`
4. `Platform-main/aixblock_labeltool/core/utils/common.py`
5. `ML-Backend-main/yolo/run_local_9092.py`

Build/runtime artifacts updated:

- `Platform-main/frontend/build/*` (rebuilt UI bundle)
- Current runtime logs in `Platform-main/*.log` and `ML-Backend-main/yolo/run9092.*.log`

---

## 13. Operational Quick Checklist Before Demo

1. Confirm 3 services are up (`8090`, worker, `9092`).
2. Open `http://127.0.0.1:8090/projects/1/data?tab=1`.
3. Hard refresh browser (`Ctrl+Shift+R`) if stale UI appears.
4. Confirm task list and editor both load.
5. Keep log tails open in 3 terminals for live troubleshooting.
6. Verify storage IAM beforehand if demo includes GCS import.

