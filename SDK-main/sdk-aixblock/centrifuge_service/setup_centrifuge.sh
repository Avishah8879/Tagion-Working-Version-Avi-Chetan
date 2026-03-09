#!/bin/bash

# Kiểm tra tham số
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 <user_id> <channel> <host_name> <token>"
    exit 1
fi

USER_ID="$1"
CHANNEL="$2"
HOST_NAME="$3"
TOKEN="$4"

# Đường dẫn đến file dịch vụ
SERVICE_FILE="/etc/systemd/system/centrifuge.service"

# Dừng và xóa dịch vụ cũ nếu đã tồn tại
if systemctl is-active --quiet centrifuge.service; then
    echo "Dừng dịch vụ centrifuge.service..."
    sudo systemctl stop centrifuge.service
fi

if systemctl list-units --full -all | grep -Fq centrifuge.service; then
    echo "Xóa dịch vụ centrifuge.service cũ..."
    sudo systemctl disable centrifuge.service
    sudo rm -f $SERVICE_FILE
fi

# Cài đặt pip nếu chưa có
if ! command -v pip &> /dev/null; then
    echo "pip không được cài đặt. Cài đặt pip..."
    sudo apt-get update
    sudo apt-get install -y python3-pip
fi

# Cài đặt virtualenv nếu chưa có
if ! command -v virtualenv &> /dev/null; then
    echo "virtualenv không được cài đặt. Cài đặt virtualenv..."
    pip install virtualenv
fi

# Tạo và kích hoạt môi trường ảo
VENV_DIR="centrifuge_env"

if [ ! -d "$VENV_DIR" ]; then
    echo "Tạo môi trường ảo..."
    virtualenv "$VENV_DIR"
fi

# Kích hoạt môi trường ảo
source "$VENV_DIR/bin/activate"

# Cài đặt các thư viện cần thiết trong môi trường ảo
echo "Cài đặt các thư viện cần thiết..."
pip install centrifuge-python==0.3.0 requests psutil

# Tạo file dịch vụ systemd mới
cat <<EOL | sudo tee $SERVICE_FILE
[Unit]
Description=Centrifuge Service
After=network.target

[Service]
User=$(whoami)
Environment="PYTHONPATH=$(pwd)"
WorkingDirectory=$(pwd)
ExecStart=/bin/bash -c 'source $(pwd)/centrifuge_env/bin/activate && $(pwd)/centrifuge_env/bin/python $(pwd)/centrifuge_service.py $USER_ID $CHANNEL $HOST_NAME $TOKEN'
Restart=always

[Install]
WantedBy=multi-user.target
EOL

# Tải lại systemd và khởi động dịch vụ
sudo systemctl daemon-reload
sudo systemctl enable centrifuge.service
sudo systemctl start centrifuge.service

echo "Centrifuge service has been set up and started."
