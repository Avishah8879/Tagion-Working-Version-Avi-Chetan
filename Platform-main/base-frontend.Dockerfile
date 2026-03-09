FROM wowai/aixblock-fe-build:1.0.0

COPY general-editor/package.json /general-editor/package.json
WORKDIR /general-editor
RUN npm install --legacy-peer-deps

COPY react-image-annotate/package.json /react-image-annotate/package.json
WORKDIR /react-image-annotate
RUN npm install --legacy-peer-deps

COPY three-dimensional-editor/package.json /three-dimensional-editor/package.json
WORKDIR /three-dimensional-editor
RUN yarn install

COPY tool-llm-editor/package.json /tool-llm-editor/package.json
WORKDIR /tool-llm-editor
RUN yarn install

COPY frontend/package.json /frontend/package.json
WORKDIR /frontend
RUN yarn install

CMD ["echo", "OK"]
