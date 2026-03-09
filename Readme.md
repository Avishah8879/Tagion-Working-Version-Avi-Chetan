# AIxBlock Codebase Feature Specification (Generated)

Generated on 2026-02-09.

**Scope And Method**
This document is based on direct inspection of the code and repository layout in `d:\Taigaon`. It summarizes features that are implemented or implied by the code structure, configuration, and entry points. I did not execute the code. The PDF `AIxBlock Technical Documentation.pdf` exists but was not parsed as source code.

**Top Level Map**
- `demo-repository-main` - A minimal demo repo with a static HTML page and GitHub Actions workflows.
- `ML-Backend-main` - A collection of AIxBlock ML backends (LLMs, CV, SAM2, diffusion, etc.), each packaged as a service.
- `SDK-main` - Three Python packages: AIxBlock platform core, AIxBlock ML backend SDK, and AIxBlock client SDK.
- `New folder` - A Django backend serving a React SPA for a Crowdsourcing Management UI.

**End To End Capability Summary**
The codebase covers an end-to-end AI data and ML workflow stack:
- A platform core (Django) for projects, tasks, data ingestion, labeling, and ML backend integration.
- A dedicated ML backend SDK and a large library of ready-to-run ML backends.
- A Python client SDK for external automation and API access.
- A separate React + Django web app for crowdsourcing management workflows.
- Packaging and deployment assets (Dockerfiles, docker-compose, uwsgi, SSL artifacts).

**End To End Workflows Supported By The Codebase**
1. Project creation and labeling flow.
2. Data import and export across multiple formats and storage backends.
3. ML backend setup and inference integration with project workflows.
4. Model retraining and checkpoint handling (when implemented in a backend).
5. Marketplace style workflows for compute, datasets, and models.
6. Monetization and payment flows (Stripe, PayPal, orders).
7. User, organization, and permission management.
8. Crowdsourcing management UI for user matching, projects, payments, and invoices.

---

**Feature Catalog By Area**

**AIxBlock Platform Core (`SDK-main/aixblock-core`)**
Core architecture is a Django monolith with modular apps. Feature areas are visible from app and config structure:
- Project lifecycle management in `aixblock_core/projects`.
- Task and annotation workflows in `aixblock_core/tasks` and `aixblock_core/labels_manager`.
- Annotation templates and standard views in `aixblock_core/annotation_template` and `aixblock_core/annotation_templates`.
- Data ingestion and export in `aixblock_core/data_import`, `aixblock_core/data_export`, and `aixblock_core/data_manager`.
- Storage integration layers in `aixblock_core/io_storages`.
- ML backend integration in `aixblock_core/ml`.
- Compute resource handling in `aixblock_core/computes` and marketplace features in `aixblock_core/compute_marketplace`.
- Model marketplace features in `aixblock_core/model_marketplace`.
- Orders and monetization in `aixblock_core/orders`.
- Payments and plugins in `aixblock_core/payment_plugins`, `aixblock_core/stripe_payment`, and `aixblock_core/paypal`.
- Organization management in `aixblock_core/organizations`.
- Users, authentication, and profiles in `aixblock_core/users`.
- Reward and contribution tracking in `aixblock_core/reward_point`.
- Comments and collaboration in `aixblock_core/comments`.
- Webhooks and integrations in `aixblock_core/webhooks`.
- Tutorials and guided templates in `aixblock_core/tutorials` and `aixblock_core/templates`.
- Platform configuration in `aixblock_core/configs` and feature toggles in `aixblock_core/feature_flags.json`.
- Operational entry point in `aixblock_core/server.py` including DB init, user creation, org seeding, and SSL runserver.

**Platform Core Feature Inventory (Expanded)**
- Account and authentication lifecycle management.
- Organization membership and access structure.
- Projects, tasks, and annotation structures.
- Data import workflows and dataset ingestion.
- Data export and dataset packaging.
- Storage backend abstraction and IO handling.
- ML backend registration and connections.
- Background jobs and scheduled processing.
- Marketplace modules for compute and models.
- Orders and billing lifecycle.
- Payments via Stripe and PayPal plugin modules.
- Reward points for contribution tracking.
- Comments and collaboration features.
- Webhook dispatching for external integrations.
- Tutorials and templates for onboarding and repeatable workflows.

**AIxBlock ML Backend SDK (`SDK-main/aixblock_ml`)**
This package standardizes how ML services are built and connected to AIxBlock.
- Base model and lifecycle management via `aixblock_ml/model.py`.
- Flask API endpoints in `aixblock_ml/api.py` including `/setup`, `/webhook`, `/health`, and `/model`.
- CLI commands in `aixblock_ml/server.py`:
  - `init` scaffolds a backend from templates.
  - `init-hf` scaffolds a HuggingFace oriented backend.
  - `start` runs an initialized backend.
  - `deploy` targets cloud deployments (GCP supported in code).
- Template backends in `aixblock_ml/default_configs` and `aixblock_ml/huggingface_configs`.
- CORS enabled for backend services.
- Structured exception handling for API requests.

**AIxBlock Python Client SDK (`SDK-main/sdk-aixblock`)**
This package provides client access to the AIxBlock API.
- Auth and session handling in `aixblock_sdk/client.py`.
- Project CRUD and operations in `aixblock_sdk/project.py`.
- Data management helper APIs in `aixblock_sdk/data_manager.py`.
- Workspace and user helpers in `aixblock_sdk/workspaces.py` and `aixblock_sdk/users.py`.
- Utility helpers in `aixblock_sdk/utils.py`.
- Realtime or service orchestration utilities in `sdk-aixblock/centrifuge_service`.

---

**ML Backend Library (`ML-Backend-main`)**
Each backend is a standalone ML service that follows the AIxBlock ML backend conventions:
- Dockerized deployments with `Dockerfile` and `docker-compose.yml`.
- Standard API layer via `aixblock_ml.api`.
- Swagger specs in many backends.
- TLS assets and uwsgi configs in many backends.
- Optional dashboards and metrics integrations (Prometheus, Grafana, and Centrifugo appear across multiple backends).

**ML Backend Categories And Capabilities**

General Template
- `template_ml` provides a generic scaffold with stub `predict`, `fit`, and `action` methods.

LLM And NLP Backends
- `bloom` provides text generation with Bloomz and prompt templates for QA, summarization, classification, NER, and chat.
- `deepseek-r1` provides text generation with DeepSeek R1 Distill and includes distributed and notebook assets.
- `deepseek-v3` scaffolds DeepSeek V3 integration with dataset sync hooks; pipeline instantiation is commented in code.
- `falcon` provides text generation with Falcon 3 (Instruct variants).
- `flan-t5` provides text generation with Flan-T5.
- `llama3` provides Llama 3.2 pipelines and advanced model selection in code.
- `llama4` provides Llama 4 pipeline defaults with selection logic.
- `mistral` provides Mistral 7B pipeline defaults and model selection logic.
- `qwen2` provides Qwen2 pipeline defaults and model selection logic.
- `huggingface_llm` provides a universal HF backend that can switch tasks across text, vision, audio, and multimodal pipelines.

Vision And Segmentation Backends
- `yolo` implements object detection and segmentation with Ultralytics YOLO, including polygon conversion and optional streaming UI helpers.
- `detectron2` bundles Detectron2 assets and includes action hooks for training and prediction; also includes a Gradio-based UI snippet.
- `segment_anything_2` includes SAM2 model integration and training utilities.

Video Tracking
- `yolo_realworld_video` provides video tracking with SAM2 and a detailed run guide.

Generative Image Backends
- `stable-diffusion` integrates diffusers pipelines for text-to-image generation and training configurations (SD3, SDXL, LoRA).
- `flux` integrates FLUX text-to-image models and related training configurations.

Speech And Translation
- `seamless-m4t` provides scaffolding for speech and translation with SeamlessM4T, plus finetune guides.

Cross Cutting ML Backend Features
- Dataset download and checkpoint upload hooks appear in several backends via `function_ml.py`.
- Dashboard and metric publishing via `dashboard.py` and Prometheus/Grafana helpers.
- Centrifugo real-time log streaming is implemented in multiple generation backends.

---

**Crowdsourcing Management App (`New folder`)**
This is a separate web app with a Django backend and React frontend.

Backend (`New folder/backend`)
- Django 4.2 project configured with SQLite.
- `frontend` Django app serves the React build artifacts and provides SPA routing.
- `core/urls.py` routes all non-admin paths to the SPA frontend.
- `frontend/urls.py` serves `/frontend/*` static files and falls back to `base.html`.

Frontend (`New folder/frontend`)
- CRA + CRACO React app with TypeScript and Sass.
- Global entry and mount function `window.UIRender` in `src/index.tsx`.
- Route map defined in `src/router.tsx` includes:
  - Authentication: Login, Signup.
  - Project management: Create, list, details, email templates, form templates, documents.
  - Profile and account: Information, balance, translation, settings.
  - Payments and invoices.
  - Crowdsourcing pool view.
  - User management and matching users.
- API abstraction in `src/providers/ApiProvider.tsx` with endpoint definitions in `src/endpoints.ts`.
- Frontend expects `window.APP_SETTINGS.hostname` for API host injection.

**Crowdsourcing Management Feature Inventory (Expanded)**
- Authentication flows and public guest layouts.
- User profile, translation preferences, and settings pages.
- Project creation and multi-step templates.
- Project lists and detailed project views.
- Email and form template management.
- Project document management.
- Crowd pool and user matching views.
- User management and detail views.
- Payment and invoice views.

---

**Demo Repository (`demo-repository-main`)**
- Static HTML page (`index.html`).
- `@primer/css` dependency declared but not referenced in HTML.
- GitHub Actions workflows:
  - Auto-assign for issues and PRs.
  - HTML validation with `proof-html`.

---

**Interface And API Surface**
- AIxBlock ML backends expose `/setup`, `/webhook`, `/health`, and `/model` in the SDK.
- Backend templates include stubs for `predict`, `fit`, and `action` APIs.
- The Crowdsourcing app frontend defines API endpoints for `login`, `signup`, and `whoami` and uses a generic fetch wrapper.
- The Python client SDK provides project listing, creation, deletion, and other REST operations.

**Deployment And Operations**
- Docker and docker-compose available across most ML backends.
- uwsgi config files included for production-ready deployments.
- TLS certificates and keys are checked in alongside several ML backends.
- `aixblock-core` provides a server entry with SSL runserver and DB initialization helpers.
- `aixblock_ml` includes CLI scaffolding and deployment targets (GCP supported in code).
- Multiple ML backends include dashboard and Prometheus/Grafana integration for monitoring.

**Security And Risk Observations**
These are important implementation details derived directly from code inspection:
- Several ML backend files include hardcoded access tokens and third-party credentials. These should be rotated and moved to environment variables.
- TLS private keys and certificates are stored in repository directories for multiple backends.
- Some Django settings in `New folder/backend` are in debug mode with a hardcoded secret key.
- Some ML backends return placeholder or empty predictions and are effectively templates until customized.
- `sdk-aixblock/README.md` contains plaintext publish commands and credentials that should not be stored in source control.

**Notable Gaps And Incomplete Features**
- Some model pipelines are commented out and need activation or configuration at runtime.
- `ApiProvider` in the React app is defined but not currently wired into the provider composition.
- Several ML backends include extensive scaffolding but minimal actual inference logic by default.

**Key Entry Points**
- AIxBlock platform: `SDK-main/aixblock-core/aixblock_core/server.py`.
- AIxBlock ML backend SDK CLI: `SDK-main/aixblock_ml/aixblock_ml/server.py`.
- ML backends: each subfolder in `ML-Backend-main` has `main.py` and `model.py`.
- Crowdsourcing app backend: `New folder/backend/manage.py`.
- Crowdsourcing app frontend entry: `New folder/frontend/src/index.tsx`.

**Appendix: File Inventory Highlights**
- ML backend templates: `ML-Backend-main/template_ml`.
- LLM backends: `ML-Backend-main/bloom`, `ML-Backend-main/deepseek-r1`, `ML-Backend-main/deepseek-v3`, `ML-Backend-main/falcon`, `ML-Backend-main/flan-t5`, `ML-Backend-main/llama3`, `ML-Backend-main/llama4`, `ML-Backend-main/mistral`, `ML-Backend-main/qwen2`, `ML-Backend-main/huggingface_llm`.
- Vision backends: `ML-Backend-main/yolo`, `ML-Backend-main/detectron2`, `ML-Backend-main/segment_anything_2`, `ML-Backend-main/yolo_realworld_video`.
- Generative image backends: `ML-Backend-main/stable-diffusion`, `ML-Backend-main/flux`.
- Speech and translation: `ML-Backend-main/seamless-m4t`.
- Platform core: `SDK-main/aixblock-core`.
- ML backend SDK: `SDK-main/aixblock_ml`.
- Client SDK: `SDK-main/sdk-aixblock`.
- Crowdsourcing app: `New folder`.
- Demo repo: `demo-repository-main`.

**If You Want A Deeper Spec**
This document can be expanded into a more formal specification per module or per API endpoint. For that, I would enumerate each Django app API surface and each ML backend request and response contract.
