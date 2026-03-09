from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import Dict, Any, Optional
# from model import MyModel
import os
import threading
import subprocess
import psutil
from pathlib import Path
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from prometheus_client import push_to_gateway, CollectorRegistry
from pydantic import BaseModel
from dashboard import push_info_to_dashboard, genarate_dashboard, get_public_dashboard
from loki_logger_handler.loki_logger_handler import LokiLoggerHandler
from fastapi.responses import JSONResponse

# Models for request validation
class InstallServiceRequest(BaseModel):
    git: str

class ServiceInfoRequest(BaseModel):
    directory: str
    port_map: Optional[int] = None

class StopServiceRequest(BaseModel):
    port_map: int
    directory: Optional[str] = None

class DashboardRequest(BaseModel):
    directory: str

app = FastAPI(
    title="MyModel API",
    openapi_url="/swagger.json",
    docs_url="/swagger"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus and Loki configuration
LOKI_URL = os.getenv("LOKI_URL", "http://207.246.109.178:3100")
JOB_NAME = os.getenv("JOB_NAME", "test-fastapi")
PUSH_GATEWAY_URL = os.getenv("PUSH_GATEWAY_URL", "http://207.246.109.178:9091")
JOB_INTERVAL = int(os.getenv("JOB_INTERVAL", 60))

registry = CollectorRegistry()

# Initialize scheduler and logger
scheduler = BackgroundScheduler()

logger = logging.getLogger("custom_logger")
logger.setLevel(logging.DEBUG)

custom_handler = LokiLoggerHandler(
    url=f"{LOKI_URL}/loki/api/v1/push",
    labels={"job_name": JOB_NAME},
    label_keys={},
)

logger.addHandler(custom_handler)

# model = MyModel()

def push_metrics(job_name: str):
    print("=====", job_name)
    try:
        push_to_gateway(PUSH_GATEWAY_URL, job=job_name, registry=registry)
        push_info_to_dashboard(job_name)
    except Exception as e:
        print("Error push to gateway: ", e)

# Start the scheduler
try:
    scheduler.add_job(
        id="PushMetricToGateway",
        func=push_metrics,
        args=[JOB_NAME],
        trigger="interval",
        seconds=JOB_INTERVAL
    )
    scheduler.start()
    genarate_dashboard(JOB_NAME)
except Exception as e:
    print("Error setting up scheduler: ", e)

# @app.post("/action")
# async def action(project: str, command: str, collection: str, data: Optional[Dict[str, Any]] = None):
#     try:
#         result = model.action(project, command, collection, **(data or {}))
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @app.post("/model")
# async def model_endpoint(data: Optional[Dict[str, Any]] = None):
#     try:
#         result = model.model(**(data or {}))
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @app.post("/model-trial")
# async def model_trial(project: str, data: Optional[Dict[str, Any]] = None):
#     try:
#         result = model.model_trial(project, **(data or {}))
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @app.post("/download")
# async def download(project: str, data: Optional[Dict[str, Any]] = None):
#     try:
#         result = model.download(project, **(data or {}))
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @app.get("/downloads")
# async def download_file(path: str):
#     if not path:
#         raise HTTPException(status_code=400, detail="File name is required")
    
#     current_dir = os.getcwd()
#     full_path = os.path.join(current_dir, path)
    
#     if not os.path.exists(full_path):
#         raise HTTPException(status_code=404, detail="File not found")
    
#     return FileResponse(full_path, filename=os.path.basename(full_path))

@app.post("/install_service")
async def install_service(request: InstallServiceRequest):
    git = request.git

    base_dir = "runs"
    os.makedirs(base_dir, exist_ok=True)
    
    run_index = 1
    while os.path.exists(f"{base_dir}-{run_index}"):
        run_index += 1

    upload_folder = f"{base_dir}-{run_index}"
    os.makedirs(upload_folder, exist_ok=True)

    logger.info(f"Bắt đầu clone repo từ {git} vào thư mục {upload_folder}")

    # Clone repo vào thư mục vừa tạo
    command = f"git clone {git} {upload_folder}"
    response = subprocess.run(command, shell=True, text=True)
    response = subprocess.run(command, shell=True)

    if response.returncode == 0:
        print("Git clone thành công:", response.stdout)
        logger.info(f"Git clone thành công: {response.stdout}")
    else:
        print("Lỗi khi clone git:", response.stderr)
        logger.error(f"Lỗi khi clone git: {response.stderr}")

    job_name = f'{JOB_NAME}_{upload_folder}'

    existing_job = scheduler.get_job(job_name)
    if existing_job:
        scheduler.remove_job(job_name)

    try:
        from datetime import datetime
        scheduler.add_job(
            id=job_name,
            func=push_metrics,
            args=[job_name],
            trigger="interval",
            seconds=JOB_INTERVAL,
            replace_existing=True
        )
    except Exception as e:
        logging.error(f"Lỗi khi thêm job: {e}")

    # import time
    # time.sleep(20)
    try:
        genarate_dashboard(job_name)
    except Exception as e:
        logging.error(f"Lỗi khi thêm job: {e}")
    run_logger = logging.getLogger(f"run_logger_{upload_folder}")
    run_logger.setLevel(logging.DEBUG)

    # Create an instance of the custom handler
    log_handler = LokiLoggerHandler(
        url=f"{LOKI_URL}/loki/api/v1/push",
        labels={"job_name": job_name},
        label_keys={},
    )

    run_logger.addHandler(log_handler)

    # Sử dụng môi trường ảo thay vì cài trực tiếp requirements
    requirements_file = Path(f"{upload_folder}/requirements.txt")
    load_model_file = Path(f"{upload_folder}/load_model.py")

    if requirements_file.is_file():
        venv_path = f"{upload_folder}/venv"
        subprocess.run(f"python -m venv {venv_path}", shell=True)

        pip_install_cmd = f"{venv_path}/bin/pip install -r {requirements_file}"
        run_logger.info(f"Đang cài đặt dependencies từ {requirements_file}")
        print(f"Đang cài đặt dependencies từ {requirements_file}")

        process = subprocess.Popen(
            pip_install_cmd, shell=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True
        )

        while True:
            output = process.stdout.readline()
            error = process.stderr.readline()
            if output:
                run_logger.info(output.strip())
                print(output.strip())
            if error:
                run_logger.error(error.strip())
                print(error.strip())
            if output == "" and error == "" and process.poll() is not None:
                break

        if process.returncode == 0:
            run_logger.info("Cài đặt dependencies thành công")
            print("Cài đặt dependencies thành công")
        else:
            run_logger.error("Lỗi khi cài đặt dependencies")
            print("Lỗi khi cài đặt dependencies")

    if load_model_file.is_file():
        venv_path = f"{upload_folder}/venv"
        load_model_cmd = f"{venv_path}/bin/python {load_model_file}"
        print(load_model_cmd)
        run_logger.info(f"Đang load model từ {load_model_file}")

        process = subprocess.Popen(
            load_model_cmd, shell=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1  # bufsize=1 giúp giảm buffering
        )

        # Đọc stdout và stderr từng dòng theo thời gian thực
        for line in iter(process.stdout.readline, ''):
            run_logger.info(line.strip())
            print(line.strip())

        for line in iter(process.stderr.readline, ''):
            run_logger.error(line.strip())
            print(line.strip())

        process.stdout.close()
        process.stderr.close()
        process.wait()  # Chờ tiến trình kết thúc
        run_logger.info(f"Hoàn thành load model từ {load_model_file}")
        print(f"Hoàn thành load model từ {load_model_file}")

    # Chạy app.py nếu tồn tại
    # app_file = Path(f"{upload_folder}/app.py")
    # main_file = Path(f"{upload_folder}/main.py")

    def run_app(script_name):
        run_app_cmd = f"cd {upload_folder} && venv/bin/python {script_name}"
        print(run_app_cmd)
        run_logger.info(f"Đang chạy {script_name} trong thư mục {upload_folder}")

        def stream_output(pipe, logger_func):
            for line in iter(pipe.readline, ''):
                line = line.strip()
                if line:
                    print(line)            # Hiển thị ra terminal
                    logger_func(line)      # Ghi vào log
            pipe.close()

        process = subprocess.Popen(
            run_app_cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        # Tạo thread để đọc stdout và stderr song song
        stdout_thread = threading.Thread(target=stream_output, args=(process.stdout, run_logger.info))
        stderr_thread = threading.Thread(target=stream_output, args=(process.stderr, run_logger.error))

        stdout_thread.start()
        stderr_thread.start()

        # Chờ tiến trình con và 2 thread hoàn tất
        process.wait()
        stdout_thread.join()
        stderr_thread.join()
        # process.wait()  # Chờ tiến trình kết thúc
        run_logger.info(f"Hoàn thành chạy {script_name}")

    # Chạy app theo file main.py hoặc app.py nếu có
    import threading
    if Path(f"{upload_folder}/main.py").is_file():
        thread = threading.Thread(target=run_app, args=("main.py",))
        thread.start()
    elif Path(f"{upload_folder}/app.py").is_file():
        thread = threading.Thread(target=run_app, args=("app.py",))
        thread.start()

    return {
            "message": "Đã thực hiện chạy thành công.",
            "file_runs": upload_folder
            }

@app.post("/service-info")
async def service_info(request: ServiceInfoRequest):
    import re
    directory = request.directory
    port_map = request.port_map
    subprocess.run(f"ls {directory}", shell=True)
    # subprocess.run(f"lsof", shell=True)
    # subprocess.run(f"lsof +D {directory}", shell=True)
    if not directory:
        return JSONResponse(content={"error": "Missing directory parameter"}, status_code=400)
    
    try:
        # 1️⃣ Lấy danh sách PID của tiến trình đang chạy trong thư mục
        pid_command = f"lsof +D {directory} | grep python | awk '{{print $2}}' | sort -u"
        pid_result = subprocess.run(pid_command, shell=True, capture_output=True, text=True)

        # 2️⃣ Kiểm tra nếu không có PID nào
        pids = pid_result.stdout.strip().split("\n")
        pids = [pid for pid in pids if pid]  # Lọc ra PID hợp lệ
        if not pids:
            return JSONResponse(content={"error": "Not found PIDs."}, status_code=400)
            
        print(f"🔍 Tìm thấy các PID: {pids}")

        # 3️⃣ Lặp qua từng PID, lấy danh sách port đang mở
        unique_ports = set()  # Dùng `set` để tránh trùng lặp port
        for pid in pids:
            port_command = f"lsof -Pan -p {pid} -i | grep LISTEN | awk '{{print $9}}'"
            print(f"🔍 Tìm thấy các port: {port_command}")
            port_result = subprocess.run(port_command, shell=True, capture_output=True, text=True)
            
            for line in port_result.stdout.strip().split("\n"):
                match = re.search(r":(\d+)$", line)  # Tìm số port ở cuối dòng
                if match:
                    max_retries = 3
                    retry_count = 0
                    while retry_count < max_retries:
                        try:
                            unique_ports.add(match.group(1))  # Lấy số port
                            break  # Exit the loop if successful
                        except Exception as e:
                            retry_count += 1
                            time.sleep(10)
                            print(f"Port adding attempt {retry_count} failed: {str(e)}")
                            if retry_count >= max_retries:
                                print(f"Failed to add port after {max_retries} attempts")

                    def socat():
                        socat_cmd = f"socat TCP-LISTEN:{port_map},fork TCP:localhost:{match.group(1)}"
                        print(socat_cmd)
                        subprocess.run(socat_cmd, shell=True)
                    
                    thread = threading.Thread(target=socat, args=())
                    thread.start()
                    break
        
        return {
            "port_used": match.group(1),
            "port_map": port_map
        }

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.post("/stop-service")
async def stop_service(request: StopServiceRequest):
    directory = request.directory
    port_map = request.port_map
    
    # if not port_map:
    #     return JSONResponse(content={"error": "Missing port_map parameter"}, status_code=400)
    
    try:
        # 1️⃣ Tìm PID của tiến trình `socat` đang sử dụng port_map
        find_socat_pid_cmd = f"lsof -t -i TCP:{port_map}"
        socat_pid = subprocess.run(find_socat_pid_cmd, shell=True, capture_output=True, text=True).stdout.strip()
        
        if not socat_pid:
            return JSONResponse(content={"error": "No socat process found for the given port_map."}, status_code=400)
        
        # 2️⃣ Lấy lệnh khởi động của socat để tìm port đích
        find_socat_cmdline_cmd = f"ps -o args= -p {socat_pid}"
        socat_cmdline = subprocess.run(find_socat_cmdline_cmd, shell=True, capture_output=True, text=True).stdout.strip()
        
        # 3️⃣ Trích xuất port local từ lệnh socat
        import re
        match = re.search(r'TCP:localhost:(\d+)', socat_cmdline)
        if not match:
            return JSONResponse(content={"error": "Could not determine mapped local port."}, status_code=400)
        
        local_port = match.group(1)
        
        # 4️⃣ Tìm PID của tiến trình đang sử dụng port local này
        find_pid_cmd = f"lsof -t -i TCP:{local_port}"
        local_pid = subprocess.run(find_pid_cmd, shell=True, capture_output=True, text=True).stdout.strip()
        
        if not local_pid:
            return JSONResponse(content={"error": "No process found using the mapped local port."}, status_code=400)
        
        # # 5️⃣ Tìm thư mục đang thực thi của tiến trình local
        # find_directory_cmd = f"lsof -p {local_pid} | grep cwd | awk '{{print $NF}}'"
        # directory = subprocess.run(find_directory_cmd, shell=True, capture_output=True, text=True).stdout.strip()
        
        # 6️⃣ Kill tiến trình `socat` và tiến trình local
        subprocess.run(f"kill -9 {socat_pid}", shell=True)
        subprocess.run(f"kill -9 {local_pid}", shell=True)
    except Exception as e:
        print(e)
        
    try:
        # 7️⃣ Xóa thư mục
        if os.path.exists(directory):
            subprocess.run(f"rm -rf {directory}", shell=True)
        
        return {
            "message": "Service stopped successfully",
            "socat_pid": socat_pid,
            "local_port": local_port,
            "local_pid": local_pid,
            "directory": directory
        }
    
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.get("/check_service")
async def check_service():
    metrics = {}

    # Check CPU usage
    metrics["CPU"] = psutil.cpu_percent(interval=1)

    # Check RAM usage
    ram = psutil.virtual_memory()
    metrics["RAM"] = ram.percent

    # Check Disk usage
    disk = psutil.disk_usage("/")
    metrics["Disk"] = disk.percent

    # Check GPU usage
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True
        )
        gpu_usage = [int(line) for line in result.stdout.strip().split("\n")]
        metrics["GPU"] = max(gpu_usage) if gpu_usage else 0
    except Exception:
        metrics["GPU"] = "N/A (NVIDIA-SMI not found)"

    # Filter high usage metrics (>70%)
    high_usage = {k: v for k, v in metrics.items() if isinstance(v, (int, float)) and v > 70}
    return high_usage

@app.post("/dashboard")
async def dashboard(request: DashboardRequest):
    job_name = f'{JOB_NAME}_{request.directory}'
    url = get_public_dashboard(job_name)
    return {"url": url}

# @app.on_event("shutdown")
# async def shutdown_event():
#     scheduler.shutdown()

if __name__ == "__main__":
    import uvicorn
    import ssl

    ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ssl_context.load_cert_chain(
        certfile="ssl/cert.pem",
        keyfile="ssl/key.pem"
    )

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9090,
        ssl_keyfile="ssl/key.pem",
        ssl_certfile="ssl/cert.pem"
    )
