FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    AIXBLOCK_DIR=/aixblock \
    SETUPTOOLS_USE_DISTUTILS=stdlib

RUN mkdir $AIXBLOCK_DIR
WORKDIR $AIXBLOCK_DIR

RUN apt-get update && apt-get install ffmpeg libsm6 libxext6  -y
RUN apt-get update
RUN apt install -y libgl1-mesa-glx

RUN set -eux \
 && apt-get update \
 && apt-get install --no-install-recommends --no-install-suggests -y \
    build-essential postgresql-client libmysqlclient-dev mysql-client python3-pip python3-dev \
    git libxml2-dev libxslt-dev zlib1g-dev gnupg curl lsb-release libpq-dev && \
    apt-get purge --assume-yes --auto-remove --option APT::AutoRemove::RecommendsImportant=false \
     --option APT::AutoRemove::SuggestsImportant=false && rm -rf /var/lib/apt/lists/* /tmp/*

RUN python3 -m pip install --upgrade pip
RUN python3 -m pip install pip_system_certs
RUN python3 -m pip install opencv-python
RUN python3 -m pip install Pillow
RUN python3 -m pip install nltk

RUN apt-get update --fix-missing && apt-get install libsm6 libxext6  -y
RUN python3 -m pip install setuptools uwsgi uwsgitop

RUN set -eux; \
    curl -sSL https://nginx.org/keys/nginx_signing.key | apt-key add - && \
    echo "deb https://nginx.org/packages/mainline/ubuntu/ $(lsb_release -cs) nginx" >> /etc/apt/sources.list && \
    apt-get update && apt-get install -y nginx && \
    apt-get purge --assume-yes --auto-remove --option APT::AutoRemove::RecommendsImportant=false \
     --option APT::AutoRemove::SuggestsImportant=false && rm -rf /var/lib/apt/lists/* /tmp/* && \
    nginx -v

RUN apt-get update && \
    apt-get install -y \
        openssh-server

RUN mkdir -p /root/.ssh && \
    chmod 0700 /root/.ssh

RUN python3 -m pip install ffprobe-python
RUN python3 -m pip install ffmpeg-python==0.2.0

COPY --chown=1001:0 deploy/requirements-mw.txt .
RUN python3 -m pip install -r requirements-mw.txt

COPY --chown=1001:0 deploy/requirements.txt .
RUN python3 -m pip install -r requirements.txt

CMD ["python3", "-V"]
