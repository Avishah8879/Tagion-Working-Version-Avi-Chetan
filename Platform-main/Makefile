include .env
export

DIR_GE:=general-editor
DIR_RIA:=react-image-annotate
DIR_LLM:=tool-llm-editor
DIR_UI:=frontend

# Run Django dev server with Sqlite
run-dev-ssl:
	DJANGO_DB=sqlite LOG_DIR=tmp DEBUG=true LOG_LEVEL=DEBUG DJANGO_SETTINGS_MODULE=core.settings.aixblock_labeltool python3.10 aixblock_labeltool/manage.py runsslserver

# Run Django dev migrations with Sqlite
migrate-dev:
	DJANGO_DB=sqlite python3.10 aixblock_labeltool/manage.py migrate

create-admin:
	DJANGO_DB=sqlite python3.10 aixblock_labeltool/manage.py createsuperuser --email admin@wow-ai.com

make-migrate:
	DJANGO_DB=sqlite LOG_DIR=tmp DEBUG=true LOG_LEVEL=DEBUG DJANGO_SETTINGS_MODULE=core.settings.aixblock_labeltool python3.10 aixblock_labeltool/manage.py  makemigrations 

# Run Django dev shell environment with Sqlite
shell-dev:
	DJANGO_DB=sqlite LOG_DIR=tmp DEBUG=true LOG_LEVEL=DEBUG DJANGO_SETTINGS_MODULE=core.settings.aixblock_labeltool python3.10 aixblock_labeltool/manage.py shell_plus

# Install modules
frontend-setup:
	cd $(DIR_UI) && npm install --legacy-peer-deps && npm run download:all;

# Fetch DM and LSF
frontend-fetch:
	cd $(DIR_UI) && npm run download:all;

# Build frontend continuously on files changes
frontend-watch:
	cd $(DIR_UI) && npm start

# Build production-ready optimized bundle
frontend-build:
	cd $(DIR_UI) && npm ci && npx webpack && npm run build:production

lsf-build:
	cd $(DIR_GE) && npm run build:module

# Build RIA package and copy built assets to DM2 and LS
ria-build:
	cd $(DIR_RIA) && npm run build

# Build LLM package and copy built assets to DM2 and LS
llm-build:
	cd $(DIR_LLM) && npm run build

# Build new UI
ui-build:
	cd $(DIR_UI) \
		&& npm run build

delete-pycache:
	find . | grep -E "(__pycache__|\.pyc$$)" | xargs rm -rf

# Build release
release:
	make ria-build && make ui-build && make lsf-build && make frontend-build && python3.10 aixblock_labeltool/manage.py collectstatic --no-input

docker-build:
	DOCKER_BUILDKIT=1 docker build -t $(AIXBLOCK_IMAGE_NAME):$(AIXBLOCK_IMAGE_VERSION) -t $(AIXBLOCK_IMAGE_NAME):latest .

docker-push:
	docker push $(AIXBLOCK_IMAGE_NAME):$(AIXBLOCK_IMAGE_VERSION)
	docker push $(AIXBLOCK_IMAGE_NAME):latest
docker-release:
#--no-cache
	DOCKER_BUILDKIT=1 docker build  -t $(AIXBLOCK_IMAGE_NAME):$(AIXBLOCK_IMAGE_VERSION) -t $(AIXBLOCK_IMAGE_NAME):latest .
	docker push $(AIXBLOCK_IMAGE_NAME):$(AIXBLOCK_IMAGE_VERSION)
	docker push $(AIXBLOCK_IMAGE_NAME):latest

# Run tests
test:
	cd aixblock_labeltool && DJANGO_DB=sqlite pytest -v -m "not integration_tests"

debug:
	make ria-build && cd frontend && npm ci && npx webpack && cd ../.. && python3.10 aixblock_labeltool/manage.py collectstatic --no-input && make run-dev


# build with bun.sh
frontend-bun:
	cd frontend && bun install && bun run build
general-editor-bun:
	cd general-editor && bun install && bun run build:module
react-image-annotate-bun:
	cd react-image-annotate && bun install && bun run build
tool-llm-editor-bun:
	cd tool-llm-editor && bun install && bun run build
three-dimensional-editor-bun:
	cd three-dimensional-editor && bun install && bun run build
# run dev with bunsh - windowns - linux - mac
bun-build:
	make frontend-bun && make general-editor-bun && make react-image-annotate-bun && make tool-llm-editor-bun && make three-dimensional-editor-bun
	