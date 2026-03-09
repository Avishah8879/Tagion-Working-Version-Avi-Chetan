import psutil
import socket
import platform
import json
import os

def get_ip_address():
    try:
        hostname = socket.gethostname()
        ip_address = socket.gethostbyname(hostname)
        return ip_address
    except Exception as e:
        return "Unknown"

def get_system():
    hostname = socket.gethostname()
    cpu = platform.processor()
    ram = psutil.virtual_memory().total
    disk = psutil.disk_usage('/').total
    disk_type = ','.join(list(psutil.disk_partitions(all=False))[0].fstype)
    os_info = platform.system() + " " + platform.release()
    # serial_number = "123"  # Hardcode or use some logic to retrieve actual serial number
    ip_address = get_ip_address()

    system_info = [{
        "name": hostname,
        "cpu": cpu,
        "ram": str(ram),
        "storage": str(disk),
        "diskType": disk_type,
        "os": os_info,
        # "serial_number": serial_number,
        "ip": ip_address
    }]

    return json.dumps(system_info)

def get_system_info():
    # Lấy thông tin hệ thống
    hostname = socket.gethostname()
    cpu = platform.processor()
    ram_info = psutil.virtual_memory()  # Thông tin về RAM
    ram_total = ram_info.total  # Tổng RAM
    ram_available = ram_info.available  # RAM khả dụng
    ram_usage = ram_info.percent #RAM sử dụng
    disk_info = psutil.disk_usage('/')  # Thông tin về disk
    disk_total = disk_info.total  # Tổng dung lượng disk
    disk_available = disk_info.free  # Dung lượng disk khả dụng
    disk_type = psutil.disk_partitions(all=False)[0].fstype  # Kiểu disk
    os_info = platform.system() + " " + platform.release()  # Thông tin về hệ điều hành
    ip_address = get_ip_address()  # Địa chỉ IP

    # Lấy thông tin CPU
    cpu_percent = psutil.cpu_percent(interval=1)  # % CPU đang được sử dụng
    cpu_count = psutil.cpu_count()  # Số lượng lõi CPU

    # Tạo cấu trúc thông tin hệ thống
    system_info = [{
        "name": hostname,
        "cpu": cpu, 
        "cpu_count": cpu_count,
        "cpu_percent": cpu_percent,  # % CPU đang được sử dụng
        "cpu_usage": (cpu_percent / (cpu_count*100)) * 100,
        "ram": ram_total / (1024 ** 3),  # Tổng RAM
        "ram_available": ram_available / (1024 ** 3),  # RAM khả dụng
        "ram_usage": ram_usage,
        "storage": disk_total / (1024 ** 3),  # Tổng dung lượng disk
        "available_storage": disk_available / (1024 ** 3),  # Dung lượng disk khả dụng
        "diskType": disk_type,  # Kiểu disk
        "os": os_info,  # Thông tin hệ điều hành
        "ip": ip_address,  # Địa chỉ IP
    }]

    return json.dumps(system_info)

if __name__ == "__main__":
    print(get_system_info())
