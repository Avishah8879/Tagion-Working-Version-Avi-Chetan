FROM wowai/aixblock-fe-build:1.1.0 AS base-fe-builder


FROM base-fe-builder AS ge-builder
COPY general-editor /general-editor
WORKDIR /general-editor
RUN npm install --legacy-peer-deps
RUN npm run --loglevel=error build:module


FROM base-fe-builder AS ria-builder
COPY react-image-annotate /react-image-annotate
WORKDIR /react-image-annotate
RUN npm install --legacy-peer-deps
RUN npm run build


FROM base-fe-builder AS tde-builder
COPY three-dimensional-editor /three-dimensional-editor
WORKDIR /three-dimensional-editor
RUN yarn install
RUN yarn run build


FROM base-fe-builder AS llm-builder
COPY tool-llm-editor /tool-llm-editor
WORKDIR /tool-llm-editor
RUN yarn install
RUN yarn run build


FROM base-fe-builder AS ui-builder
COPY frontend /frontend
WORKDIR /frontend
RUN yarn install
RUN yarn run build


FROM wowai/aixblock-be-build:1.1.0

ENV DJANGO_SETTINGS_MODULE=core.settings.aixblock_labeltool \
    AIXBLOCK_LABELTOOL_BASE_DATA_DIR=/aixblock/data \
    OPT_DIR=/opt/aixblock/instance-data/etc \
    AXB_PUBLIC_PORT=8080 \
    AXB_PUBLIC_SSL_PORT=8443

WORKDIR $AIXBLOCK_DIR

RUN mkdir -p /root/.ssh && \
    chmod 0700 /root/.ssh

COPY --chown=1001:0 deploy/requirements-mw.txt .
RUN python3 -m pip install -r requirements-mw.txt

COPY --chown=1001:0 deploy/requirements.txt .
RUN python3 -m pip install -r requirements.txt

COPY --chown=1001:0 . .

RUN python3 -m pip install -e . && \
    chown -R 1001:0 $AIXBLOCK_DIR && \
    chmod -R g=u $AIXBLOCK_DIR

RUN python3 -m pip cache purge
RUN apt-get clean

RUN python3 aixblock_labeltool/manage.py collectstatic --no-input && \
    chown -R 1001:0 $AIXBLOCK_DIR && \
    chmod -R g=u $AIXBLOCK_DIR

RUN rm -rf ./frontend
COPY --chown=1001:0 --from=ui-builder /frontend/build /aixblock/frontend/build

RUN rm -rf ./general-editor
COPY --chown=1001:0 --from=ge-builder /general-editor/build /aixblock/general-editor/build

RUN rm -rf ./react-image-annotate
COPY --chown=1001:0 --from=ria-builder /react-image-annotate/build /aixblock/react-image-annotate/build

RUN rm -rf ./three-dimensional-editor
COPY --chown=1001:0 --from=tde-builder /three-dimensional-editor/build /aixblock/three-dimensional-editor/build

RUN rm -rf ./tool-llm-editor
COPY --chown=1001:0 --from=llm-builder /tool-llm-editor/build /aixblock/tool-llm-editor/build

ENV HOME=/aixblock

EXPOSE $AXB_PUBLIC_PORT
EXPOSE $AXB_PUBLIC_SSL_PORT

ENTRYPOINT ["./deploy/docker-entrypoint.sh"]
# ENTRYPOINT ["./deploy/run-platform.sh"]
CMD ["aixblock-labeltool"]

