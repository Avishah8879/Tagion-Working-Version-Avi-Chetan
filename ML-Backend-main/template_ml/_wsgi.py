import json
from multiprocessing import Process
import os
import argparse
import logging
import logging.config

from flask_cors import CORS
from aixblock_ml.api import init_app
from model import MyModel
from flask import Flask, jsonify, send_from_directory, send_file, request, abort
import subprocess
from pathlib import Path
import threading
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
from dashboard import push_info_to_dashboard, genarate_dashboard, get_public_dashboard
from flask_apscheduler import APScheduler
from loki_logger_handler.loki_logger_handler import LokiLoggerHandler

_DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

LOKI_URL = os.getenv("LOKI_URL", "http://207.246.109.178:3100")
JOB_NAME = os.getenv("JOB_NAME", "job2")
PUSH_GATEWAY_URL = os.getenv("PUSH_GATEWAY_URL", "http://207.246.109.178:9091")
JOB_INTERVAL = int(os.getenv("JOB_INTERVAL", 30))

class Config:
    SCHEDULER_API_ENABLED = True

scheduler = APScheduler()


logger = logging.getLogger("custom_logger")
logger.setLevel(logging.DEBUG)

# Create an instance of the custom handler
custom_handler = LokiLoggerHandler(
    url=f"{LOKI_URL}/loki/api/v1/push",
    labels={"job_name": JOB_NAME},
    label_keys={},
)

logger.addHandler(custom_handler)

def get_kwargs_from_config(config_path=_DEFAULT_CONFIG_PATH):
    if not os.path.exists(config_path):
        return dict()
    with open(config_path) as f:
        config = json.load(f)
    assert isinstance(config, dict)
    return config

def tensorboard_main(host, port, logdir):
    configuration = list([""])
    configuration.extend(["--host", host])
    configuration.extend(["--port", port])
    configuration.extend(["--logdir", logdir])

    tensorboard = tensorboard()
    tensorboard.configure(configuration)
    tensorboard.main()


def flask_main(app, host, port):
    return app.run(host=host, port=port)

if __name__ == "__main__":
    

    parser = argparse.ArgumentParser(description='AIxBlock')
    parser.add_argument(
        '-p', '--port', dest='port', type=int, default=9090,
        help='Server port')
    parser.add_argument(
        '--host', dest='host', type=str, default='0.0.0.0',
        help='Server host')
    parser.add_argument(
        '--kwargs', '--with', dest='kwargs', metavar='KEY=VAL', nargs='+', type=lambda kv: kv.split('='),
        help='Additional AIxBlockMLBase model initialization kwargs')
    parser.add_argument(
        '-d', '--debug', dest='debug', action='store_true',
        help='Switch debug mode')
    parser.add_argument(
        '--log-level', dest='log_level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], default=None,
        help='Logging level')
    parser.add_argument(
        '--model-dir', dest='model_dir', default=os.path.dirname(__file__),
        help='Directory where models are stored (relative to the project directory)')
    parser.add_argument(
        '--check', dest='check', action='store_true',
        help='Validate model instance before launching server')

    args = parser.parse_args()

    # setup logging level
    if args.log_level:
        logging.root.setLevel(args.log_level)

    def isfloat(value):
        try:
            float(value)
            return True
        except ValueError:
            return False

    def parse_kwargs():
        param = dict()
        for k, v in args.kwargs:
            if v.isdigit():
                param[k] = int(v)
            elif v == 'True' or v == 'true':
                param[k] = True
            elif v == 'False' or v == 'False':
                param[k] = False
            elif isfloat(v):
                param[k] = float(v)
            else:
                param[k] = v
        return param

    kwargs = get_kwargs_from_config()

    if args.kwargs:
        kwargs.update(parse_kwargs())

    if args.check:
        print('Check "' + MyModel.__name__ + '" instance creation..')
        model = MyModel(**kwargs)

    app = init_app(
        model_class=MyModel,
        model_dir=os.environ.get('MODEL_DIR', args.model_dir),
        redis_queue=os.environ.get('RQ_QUEUE_NAME', 'default'),
        redis_host=os.environ.get('REDIS_HOST', 'localhost'),
        redis_port=os.environ.get('REDIS_PORT', 6379),
        **kwargs
    )
    from flask import Flask, jsonify, send_from_directory
    # https://stackoverflow.com/questions/55733136/flask-swagger-ui-does-not-recognize-path-to-swagger-json
    from flask_swagger_ui import get_swaggerui_blueprint
    SWAGGER_URL = '/swagger'
    API_URL = '/swagger.json'

    # Thiết lập Swagger UI blueprint
    swagger_ui_blueprint = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "My API"}
    )

    # Đăng ký Swagger UI blueprint
    app.register_blueprint(swagger_ui_blueprint, url_prefix=SWAGGER_URL)
    app.run(host=args.host, port=args.port, debug=args.debug, ssl_context=('/app/cert.pem', '/app/privkey.pem'))
    CORS(app,resources={r"/*": {"origins": "*"}})
    from prometheus_flask_exporter import PrometheusMetrics
    metrics = PrometheusMetrics(app)
    # static information as metric
    # @metrics.do_not_track()
    metrics.info('app_info', 'Application info', version='1.0.0')

    @app.route('/swagger.json')
    def swagger_spec():
        return send_from_directory(os.getcwd(), 'swagger.json')
else:
    # for uWSGI use
    app = init_app(
        model_class=MyModel,
        model_dir=os.environ.get('MODEL_DIR', os.path.dirname(__file__)),
        redis_queue=os.environ.get('RQ_QUEUE_NAME', 'default'),
        redis_host=os.environ.get('REDIS_HOST', 'localhost'),
        redis_port=os.environ.get('REDIS_PORT', 6379)
    )

    # scheduler.start()
    if None in app.after_request_funcs:
        app.after_request_funcs[None].clear()

    from prometheus_flask_exporter import PrometheusMetrics
    # metrics = PrometheusMetrics(app)
    registry = CollectorRegistry()
    metrics = PrometheusMetrics(app, registry=registry)

    logger.info({
        "detail_info": "message",
        "trace_id": "1",
        "level": "success"
    })
    # metrics.info('app_info', 'Application info', version='1.0.0')

    from flask_swagger_ui import get_swaggerui_blueprint
    SWAGGER_URL = '/swagger'
    API_URL = '/swagger.json'

    # Thiết lập Swagger UI blueprint
    swagger_ui_blueprint = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "My API"}
    )

    try:
        push_to_gateway(PUSH_GATEWAY_URL, job=JOB_NAME, registry=registry)
        # Đăng ký Swagger UI blueprint
        app.register_blueprint(swagger_ui_blueprint, url_prefix=SWAGGER_URL)

        CORS(app,resources={r"/*": {"origins": "*"}})

        def push_metrics(job_name):
            print("=====", job_name)
            push_info_to_dashboard(job_name)

        scheduler.add_job(id="PushMetricToGateway", func=push_metrics, args=[JOB_NAME], trigger="interval", seconds=JOB_INTERVAL)
        genarate_dashboard(JOB_NAME)
    except Exception as e:
        print("Error push to gateway: ", e)

    @app.route('/swagger.json')
    def swagger_spec():
        return send_from_directory(os.getcwd(), 'swagger.json')
    
    @app.route('/downloads', methods=['GET'])
    def download_file():
        # Lấy tên file từ query parameter
        filename = request.args.get('path')
        if not filename:
            return abort(400, description="File name is required")
        
        # Tạo đường dẫn đầy đủ đến file
        current_dir = os.getcwd()
    
        # Tạo đường dẫn đầy đủ đến file
        full_path = os.path.join(current_dir, filename)
        
        # Kiểm tra xem file có tồn tại không
        if not os.path.exists(full_path):
            return abort(404, description="File not found")
        
        # Trả về file dưới dạng đính kèm
        return send_file(full_path, as_attachment=True)

    @app.route('/documents')
    def serve_index():
        # Trả về file index.html từ thư mục hiện tại
        return send_from_directory(os.getcwd(), 'index.html')
    
    @app.route("/install_service", methods=['POST'])
    def install_service():
        data = request.json  # Nhận dữ liệu từ body (JSON)
        git = data.get("git") if data else None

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

        # Chạy app.py nếu tồn tại
        # app_file = Path(f"{upload_folder}/app.py")
        # main_file = Path(f"{upload_folder}/main.py")

        def run_app(script_name):
            run_app_cmd = f"cd {upload_folder} && PYTHONUNBUFFERED=1 venv/bin/python {script_name}"
            print(run_app_cmd)
            run_logger.info(f"Đang chạy {script_name} trong thư mục {upload_folder}")

            process = subprocess.Popen(
                run_app_cmd, shell=True,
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

    @app.route('/stop-service', methods=['POST'])
    def stop_service():
        data = request.json  # Nhận dữ liệu từ body (JSON)
        port_map = data.get("port_map") if data else None
        directory = data.get("directory") if data else None
        # if not port_map:
        #     return jsonify({"error": "Missing port_map parameter"}), 400
        
        try:
            # 1️⃣ Tìm PID của tiến trình `socat` đang sử dụng port_map
            find_socat_pid_cmd = f"lsof -t -i TCP:{port_map}"
            socat_pid = subprocess.run(find_socat_pid_cmd, shell=True, capture_output=True, text=True).stdout.strip()
            
            if not socat_pid:
                return jsonify({"error": "No socat process found for the given port_map."}), 400
            
            # 2️⃣ Lấy lệnh khởi động của socat để tìm port đích
            find_socat_cmdline_cmd = f"ps -o args= -p {socat_pid}"
            socat_cmdline = subprocess.run(find_socat_cmdline_cmd, shell=True, capture_output=True, text=True).stdout.strip()
            
            # 3️⃣ Trích xuất port local từ lệnh socat
            import re
            match = re.search(r'TCP:localhost:(\d+)', socat_cmdline)
            if not match:
                return jsonify({"error": "Could not determine mapped local port."}), 400
            
            local_port = match.group(1)
            
            # 4️⃣ Tìm PID của tiến trình đang sử dụng port local này
            find_pid_cmd = f"lsof -t -i TCP:{local_port}"
            local_pid = subprocess.run(find_pid_cmd, shell=True, capture_output=True, text=True).stdout.strip()
            
            if not local_pid:
                return jsonify({"error": "No process found using the mapped local port."}), 400
            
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
            
            return jsonify({
                "message": "Service stopped successfully",
                "socat_pid": socat_pid,
                "local_port": local_port,
                "local_pid": local_pid,
                "directory": directory
            }), 200
        
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/service-info', methods=['POST'])
    def service_info():
        import re
        data = request.json  # Nhận dữ liệu từ body (JSON)
        print(data)
        directory = data.get("directory") if data else None
        port_map = data.get("port_map") if data else None

        subprocess.run(f"ls {directory}", shell=True)
        # subprocess.run(f"lsof", shell=True)
        # subprocess.run(f"lsof +D {directory}", shell=True)
        if not directory:
            return jsonify({"error": "Missing directory parameter"}), 400
        
        try:
            # 1️⃣ Lấy danh sách PID của tiến trình đang chạy trong thư mục
            pid_command = f"lsof +D {directory} | grep python | awk '{{print $2}}' | sort -u"
            pid_result = subprocess.run(pid_command, shell=True, capture_output=True, text=True)

            # 2️⃣ Kiểm tra nếu không có PID nào
            pids = pid_result.stdout.strip().split("\n")
            pids = [pid for pid in pids if pid]  # Lọc ra PID hợp lệ
            if not pids:
                return jsonify({"error": "Not found pids."}), 400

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
                        unique_ports.add(match.group(1))  # Lấy số port

                        def socat():
                            socat_cmd = f"socat TCP-LISTEN:{port_map},fork TCP:localhost:{match.group(1)}"
                            print(socat_cmd)
                            subprocess.run(socat_cmd, shell=True)
                        
                        thread = threading.Thread(target=socat, args=())
                        thread.start()
                        break
            
            return jsonify({
                "Port_used": match.group(1),
                "port_map": port_map
            }), 200  # Trả về HTTP 200 cùng danh sách cổng

        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    @app.route('/check_service', methods=['GET'])
    def check_service():
            import psutil

            metrics = {}

            # Check CPU usage
            cpu_usage = psutil.cpu_percent(interval=1)
            metrics["CPU"] = cpu_usage

            # Check RAM usage
            ram = psutil.virtual_memory()
            ram_usage = ram.percent
            metrics["RAM"] = ram_usage

            # Check Disk usage (root "/")
            disk = psutil.disk_usage("/")
            disk_usage = disk.percent
            metrics["Disk"] = disk_usage

            # Check GPU usage using nvidia-smi
            try:
                result = subprocess.run(
                    ["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, check=True
                )
                gpu_usage = [int(line) for line in result.stdout.strip().split("\n")]
                metrics["GPU"] = max(gpu_usage) if gpu_usage else 0
            except Exception as e:
                metrics["GPU"] = "N/A (NVIDIA-SMI not found)"

            # Filter metrics that exceed threshold
            high_usage = {k: v for k, v in metrics.items() if isinstance(v, (int, float)) and v > 0.7}

            return jsonify(high_usage), 200

    @app.route('/dashboard', methods=['POST'])
    def dashboard():
        data = request.json  # Nhận dữ liệu từ body (JSON)
        directory = data.get("directory") if data else None

        job_name = f'{JOB_NAME}_{directory}'

        url = get_public_dashboard(job_name)

        return jsonify({
            "url": url
        }), 200

    from threading import Thread
    def async_push_metrics():
        """
        Hàm này đẩy toàn bộ metric trong registry lên Push Gateway.
        Nó được gọi bất đồng bộ sau mỗi request.
        """
        try:
            push_to_gateway(PUSH_GATEWAY_URL, job=JOB_NAME, registry=registry)
            print("Đã push metrics tới", f"{PUSH_GATEWAY_URL}/metrics/job/{JOB_NAME}")
        except Exception as e:
            print("Lỗi khi push metrics:", e)

    @app.teardown_request
    def push_metrics_teardown(error):
        # Sử dụng thread riêng để không làm chậm quá trình teardown
        if not scheduler.running:
            scheduler.start()
        Thread(target=async_push_metrics).start()
        # return response