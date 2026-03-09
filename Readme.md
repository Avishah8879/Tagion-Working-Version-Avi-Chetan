# AIxBlock — Taigaon Working Version

> **Stable demo build** · Django + React annotation platform with YOLO auto-labelling
> Maintainers: Avi Shah · Chetan
> Last stabilised: March 2026

---

## Table of Contents

1. [What This Is](#what-this-is)
2. [Repository Layout](#repository-layout)
3. [Architecture](#architecture)
4. [Prerequisites](#prerequisites)
5. [Quick Start](#quick-start)
6. [Running the Stack](#running-the-stack)
7. [Demo Walkthrough](#demo-walkthrough)
8. [Importing Demo Data](#importing-demo-data)
9. [Bug Fixes Applied in This Build](#bug-fixes-applied-in-this-build)
10. [Frontend Build](#frontend-build)
11. [ML Backends Overview](#ml-backends-overview)
12. [Known Non-Blocking Warnings](#known-non-blocking-warnings)
13. [Security Notes](#security-notes)

---

## What This Is

AIxBlock is a full-stack AI data labelling and ML workflow platform. This repository is a working, stabilised snapshot used for live demos. It consists of:

| Component | Description |
|---|---|
| **Platform** (`Platform-main`) | Django REST API + React SPA. Handles projects, tasks, annotations, QA/QC workflows, and ML backend integration. Runs on port **8090**. |
| **YOLO ML Backend** (`ML-Backend-main/yolo`) | Flask service wrapping Ultralytics YOLO for object detection and auto-labelling. Runs on port **9092**. |
| **Additional ML Backends** (`ML-Backend-main/*`) | LLM, vision, speech, and diffusion backends — available but not required for the core demo. |
| **SDK** (`SDK-main`) | Python client SDK and ML backend SDK for external integrations. |

---

## Repository Layout

```
Taigaon_full_copy/
├── Platform-main/
│   ├── aixblock_labeltool/        # Django application
│   │   ├── core/                  # Platform core, settings, utilities
│   │   ├── projects/              # Project management
│   │   ├── tasks/                 # Task & annotation engine
│   │   ├── data_manager/          # Data manager API & views
│   │   ├── organizations/         # Org & permissions
│   │   └── users/                 # User management & roles
│   ├── frontend/                  # React SPA (TypeScript + SCSS)
│   │   ├── src/
│   │   │   ├── components/Editor/ # LSF / RIA / TDE / LLM editors
│   │   │   ├── hooks/             # Custom React hooks
│   │   │   ├── pages/             # Page components (Data, Flow, Project)
│   │   │   ├── models/            # AJV-validated TypeScript models
│   │   │   └── providers/         # Context providers (API, Auth, etc.)
│   │   └── build/                 # Production build output (pre-built)
│   ├── general-editor/            # LSF editor bundle (pre-built)
│   ├── react-image-annotate/      # RIA editor (optional, not built)
│   └── three-dimensional-editor/  # 3D/PCD editor (optional, not built)
│
├── ML-Backend-main/
│   ├── yolo/                      # ✅ Active for demo (port 9092)
│   ├── llama3/, llama4/           # LLM backends
│   ├── detectron2/                # Vision detection
│   ├── segment_anything_2/        # SAM2 segmentation
│   ├── stable-diffusion/, flux/   # Generative image
│   └── ...                        # 15+ more backends
│
├── SDK-main/
│   ├── aixblock-core/             # Platform core SDK
│   ├── aixblock_ml/               # ML backend SDK
│   └── sdk-aixblock/              # Python client SDK
│
├── demo_autolabel_import.json      # Ready-to-import demo tasks (38 tasks)
├── demo_autolabel_import_fixed.json
├── demo_autolabel_import_quick.json # Quick demo (5 tasks)
├── context.md                      # Detailed bring-up notes
└── backup_code.zip                 # Full source backup
```

---

## Architecture

```
Browser
   │
   ▼
React SPA  ──────────────────────────────────────────────
(port 8090/ui)   │                                       │
                 │ API calls                             │ WebSocket (Centrifugo)
                 ▼                                       │
         Django REST API  ◄────────────────────────────  │
         (port 8090)                                     │
              │   │                                      │
              │   └── SQLite DB (local demo)             │
              │                                          │
              ▼                                          │
       Django Worker  ◄──────────────────────────────────┘
       (background jobs)
              │
              │ Webhook / prediction requests
              ▼
       YOLO ML Backend
       (port 9092)
       Flask + Ultralytics YOLO
```

**Editor loading flow:**

```
Click task → URL ?task=<id> → useTaskHook fetches task API
    → Editor.tsx picks editor type
        ├── LSF  (Label Studio Frontend) — default, always available
        ├── RIA  (React Image Annotate) — only if assets built
        └── TDE  (3D / Point Cloud) — only if assets built
    → Editor initialises with task data including predictions
```

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Windows 10/11 | — | Stack is Windows-native |
| Python | 3.9–3.11 | Two separate venvs pre-configured |
| Node.js | 16+ | Only needed if you rebuild the frontend |
| npm | 8+ | Only needed if you rebuild the frontend |

The virtual environments are already configured in the repo:

- `Platform-main/.venv-platform` — Django + worker
- `ML-Backend-main/yolo/.venv-yolo` — YOLO Flask service

---

## Quick Start

Open **three separate PowerShell terminals** from the repo root and run one command in each.

**Terminal 1 — Django backend:**
```powershell
cd F:\Taigaon_full_copy\Platform-main
$env:PYTHONPATH = 'F:\Taigaon_full_copy\Platform-main'
$env:DJANGO_DB   = 'sqlite'
.\.venv-platform\Scripts\python.exe aixblock_labeltool\manage.py runserver 127.0.0.1:8090 --noreload
```

**Terminal 2 — Django worker:**
```powershell
cd F:\Taigaon_full_copy\Platform-main
$env:PYTHONPATH = 'F:\Taigaon_full_copy\Platform-main'
$env:DJANGO_DB   = 'sqlite'
.\.venv-platform\Scripts\python.exe aixblock_labeltool\manage.py worker --rate_limit=0
```

**Terminal 3 — YOLO ML backend:**
```powershell
cd F:\Taigaon_full_copy\ML-Backend-main\yolo
.\.venv-yolo\Scripts\python.exe run_local_9092.py
```

**Verify all three are up:**
```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8090/health
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9092/health
```

Both should return `{"status":"UP"}`.

Then open: **http://127.0.0.1:8090**

---

## Running the Stack

### Stopping all processes cleanly

Run this before a fresh restart to avoid duplicate processes:

```powershell
$targets = Get-CimInstance Win32_Process | Where-Object {
  $_.Name -eq 'python.exe' -and (
    $_.CommandLine -match 'manage.py runserver' -or
    $_.CommandLine -match 'manage.py worker'    -or
    $_.CommandLine -match 'run_local_9092.py'
  )
}
$targets | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### Environment variables

| Variable | Value | Purpose |
|---|---|---|
| `DJANGO_DB` | `sqlite` | Use SQLite instead of PostgreSQL for local demo |
| `PYTHONPATH` | `F:\Taigaon_full_copy\Platform-main` | Required for Django module discovery |

---

## Demo Walkthrough

1. **Open the platform** at http://127.0.0.1:8090 and log in.
2. **Create or open a project** — use an Object Detection template (e.g. YOLO bounding boxes).
3. **Import tasks** using one of the demo JSON files (see below).
4. **Connect the ML backend** — in project Settings → Machine Learning, add `http://127.0.0.1:9092`.
5. **Run auto-labelling** — select tasks → Actions → Retrieve Predictions.
6. **Click a task** to open the annotation editor with YOLO predictions loaded.
7. **Review, correct, and submit** annotations using the LSF editor.
8. **QA/QC workflow** — submit to QA, approve/reject via the navbar actions.

---

## Importing Demo Data

Three ready-to-use task import files are included in the repo root:

| File | Tasks | Use case |
|---|---|---|
| `demo_autolabel_import_quick.json` | 5 | Fast demo, minimal wait |
| `demo_autolabel_import.json` | 38 | Full demo dataset |
| `demo_autolabel_import_fixed.json` | 38 | Alternative encoding if import fails |

**To import:** Project → Data → Import → Upload JSON file.

Expected JSON structure:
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

## Bug Fixes Applied in This Build

This working version includes the following fixes on top of the base codebase:

### Frontend

| File | Fix |
|---|---|
| [Editor.tsx](Platform-main/frontend/src/components/Editor/Editor.tsx) | Fall back to LSF when RIA assets are not built — was showing a blank editor for image annotation projects |
| [Data.tsx](Platform-main/frontend/src/pages/Flow/Shared/Data/Data.tsx) | Removed `userRoles?.isQA/isQC` from `useEffect` deps — was causing a double-fetch on every role load; wrapped Editor in `ErrorBoundary`; fixed silent redirect on task load failure |
| [LSF.tsx](Platform-main/frontend/src/components/Editor/LSF/LSF.tsx) | Removed `userRoles` deps from `useEffect`; added full `try/catch` in `editorLoaded` with null safety for `annotations`, `predictions`, and `annotationID` |
| [useTaskHook.ts](Platform-main/frontend/src/hooks/project/task/useTaskHook.ts) | Properly resets `loading = false` and `initialized = true` when `id <= 0` — was getting stuck in loading state |
| [ErrorBoundary.tsx](Platform-main/frontend/src/components/ErrorBoundary/ErrorBoundary.tsx) | **New file** — React class ErrorBoundary with "Try Again" button; prevents editor crashes from white-screening the page |

### Backend

| File | Fix |
|---|---|
| [tasks/api.py](Platform-main/aixblock_labeltool/tasks/api.py) | Added `if user_role is not None:` guard before accessing `.is_qa` / `.is_qc` — was printing `AttributeError: 'NoneType'` on every task patch |
| [data_manager/functions.py](Platform-main/aixblock_labeltool/data_manager/functions.py) | Same null guard for `user_role` in `new_task()` |
| [tasks/models.py](Platform-main/aixblock_labeltool/tasks/models.py) | Same null guard for `user_role` in annotation validation |
| [projects/models.py](Platform-main/aixblock_labeltool/projects/models.py) | Same null guard for `user_role` in `apply_filter_task_of_user()` |
| [users/api.py](Platform-main/aixblock_labeltool/users/api.py) | Fixed null reference crash on role create — was using `user_role.is_qa` when `user_role` was `None`; now correctly uses `is_qa` from `request.data` |

---

## Frontend Build

The production build is pre-built and committed in `Platform-main/frontend/build/`. If you need to rebuild after making changes:

```powershell
cd Platform-main\frontend
npm install --legacy-peer-deps
npm run build
```

Build output is served at `/ui/static/` by Django.

**Editor assets:**

| Editor | Status | Path |
|---|---|---|
| LSF (Label Studio) | ✅ Built | `Platform-main/general-editor/frontend/` |
| RIA (React Image Annotate) | ⚠️ Not built — falls back to LSF | `Platform-main/react-image-annotate/` |
| TDE (3D Point Cloud) | ⚠️ Not built — falls back to LSF | `Platform-main/three-dimensional-editor/` |

---

## ML Backends Overview

The `ML-Backend-main/` directory contains 15+ standalone ML services. Each follows the same pattern:

```
<backend>/
├── model.py          # AIxBlockModel subclass — predict(), fit(), action()
├── main.py           # Entry point
├── _wsgi.py          # Flask app via aixblock_ml.api
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

| Category | Backends |
|---|---|
| **Active for demo** | `yolo` (port 9092) |
| **Object Detection** | `yolo`, `detectron2` |
| **Segmentation** | `segment_anything_2`, `yolo` |
| **Video Tracking** | `yolo_realworld_video` |
| **LLMs** | `llama3`, `llama4`, `mistral`, `qwen2`, `falcon`, `bloom`, `deepseek-r1`, `deepseek-v3`, `flan-t5`, `huggingface_llm` |
| **Generative Image** | `stable-diffusion`, `flux` |
| **Speech / Translation** | `seamless-m4t` |

To run any backend locally:
```powershell
cd ML-Backend-main\<backend>
.\.venv-<backend>\Scripts\python.exe run_local_<port>.py
```

---

## Known Non-Blocking Warnings

These appear in logs but do not affect demo functionality:

- `pkg_resources is deprecated` — Python packaging warning from older deps
- `pydub ffmpeg` warning — only relevant if audio transformation is needed
- `404 /static/images/no-image.jpg` — missing optional placeholder image
- `Broken pipe` log lines — from browser/health-probe request interruptions
- `No module named data_manager.actions.__pycache__` — harmless scanner skip

---

## Security Notes

> ⚠️ This is a **local demo build** only. Before any production or shared deployment:

- Rotate all credentials found in ML backend config files and move them to environment variables
- Remove TLS private keys from the repository (present in several ML backend directories)
- Set `DEBUG = False` and replace the hardcoded `SECRET_KEY` in Django settings
- Revoke any Google Cloud service account keys that were exposed during development
- Do not commit `.env` files, `*.json` credential files, or `local_settings.py`
- Enable HTTPS and proper CORS/CSRF settings for any non-localhost deployment

---

## Health Check Reference

| Service | URL | Expected response |
|---|---|---|
| Django backend | http://127.0.0.1:8090/health | `{"status":"UP"}` |
| YOLO ML backend | http://127.0.0.1:9092/health | `{"status":"UP", ...}` |
| Platform UI | http://127.0.0.1:8090 | Login page |
| Data manager | http://127.0.0.1:8090/projects/1/data?tab=1 | Task list |

---

*Built on the AIxBlock open-source annotation platform. For questions contact the maintainers.*
