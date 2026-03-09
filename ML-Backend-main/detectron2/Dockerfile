FROM python:3.10

WORKDIR /tmp
COPY requirements.txt .

ENV PYTHONUNBUFFERED=True \
    PORT=${PORT:-9090} \
    PIP_CACHE_DIR=/.cache

RUN pip install -r requirements.txt
COPY uwsgi.ini /etc/uwsgi/

WORKDIR /app
# Tải file từ Google Drive vào thư mục models
#COPY sysctl.conf /etc/sysctl.conf
#COPY redis.conf /usr/local/etc/redis/redis.conf
#COPY redis.conf /etc/redis/redis.conf

COPY . ./
RUN pip install gdown
RUN gdown 'https://drive.google.com/uc?id=16RJL8h0dK05d0PzoT-hscuD2MtFGWSxF' -O ./models/model_final_f10217.pkl

RUN chmod +x /app/entrypoint.sh
RUN apt-get update -y
# RUN apt-get install -y  gcc g++ git tk libglib2.0-0 uwsgi
RUN apt install libpq-dev -y uwsgi
RUN apt-get install ffmpeg libsm6 libxext6  -y
RUN apt-get update && apt-get install libgl1
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install opencv-python
# RUN pip install uwsgi
RUN pip install torch==1.11.0+cu115 torchvision==0.12.0+cu115 -f https://download.pytorch.org/whl/torch_stable.html  
#Please install my customized detectron2, because the original detectron2 does not have FCOS model
# RUN pip install -e git+https://github.com/nxquang2002/detectron2.git#egg=detectron2
# RUN pip install 'git+https://github.com/facebookresearch/detectron2.git'
RUN pip install -U 'git+https://github.com/facebookresearch/detectron2.git@ff53992b1985b63bd3262b5a36167098e3dada02'
RUN pip install wow_ai_ml
RUN pip install wow_ai_sdk
RUN pip install pillow==9.1.0 
RUN pip install pandas==1.3.5
#pillow==9.5.0 
RUN pip install Image
RUN pip install -U flask-cors
RUN pip install --upgrade -q git+https://github.com/huggingface/transformers
EXPOSE 9090
CMD exec gunicorn --bind :$PORT --workers 1 --threads 1 --timeout 0 _wsgi:app

# --preload