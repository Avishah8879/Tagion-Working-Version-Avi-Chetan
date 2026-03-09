from __future__ import division, print_function

import argparse
import datetime
import uuid
from flask_apscheduler import APScheduler
from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
import psutil
import os
from dotenv import load_dotenv

load_dotenv()
from loki_logger_handler.loki_logger_handler import LokiLoggerHandler
import logging
import GPUtil

JOB_NAME = os.getenv("JOB_NAME")
JOB_INTERVAL = int(os.getenv("JOB_INTERVAL"))
PUSH_GATEWAY_URL = os.getenv("PUSH_GATEWAY_URL")
LOKI_URL = os.getenv("LOKI_URL")

# Set up logging
logger = logging.getLogger("custom_logger")
logger.setLevel(logging.DEBUG)

try:
    # Create an instance of the custom handler
    custom_handler = LokiLoggerHandler(
        url=f"{LOKI_URL}/loki/api/v1/push",
        labels={"job_name": JOB_NAME},
        label_keys={},
    )
    logger.addHandler(custom_handler)
except Exception as e:
    print("Error while init LOKI: ", e)

def log_success(message, trace_id):
    logger.info({
        "detail_info": message,
        "trace_id": str(trace_id),
        "timestamp": str(datetime.datetime.now()),
        "level": "success",
    })

def log_error(message, trace_id):
    logger.error({
        "detail_info": message,
        "trace_id": str(trace_id),
        "timestamp": str(datetime.datetime.now()),
        "level": "error",
    })

def log_warning(message, trace_id):
    logger.warning({
        "detail_info": message,
        "trace_id": str(trace_id),
        "timestamp": str(datetime.datetime.now()),
        "level": "warning",
    })

def log_debug(message, trace_id):
    logger.debug({
        "detail_info": message,
        "trace_id": str(trace_id),
        "timestamp": str(datetime.datetime.now()),
        "level": "debug",
    })

scheduler = APScheduler()

def collect_system_metrics():
    registry = CollectorRegistry()

    # CPU Metrics
    cpu_usage = Gauge('cpu_usage_percent', 'CPU Usage Percentage', registry=registry)
    cpu_usage.set(psutil.cpu_percent(interval=1))

    cpu_cores = Gauge('cpu_cores', 'Number of Physical CPU Cores', registry=registry)
    cpu_cores.set(psutil.cpu_count(logical=False))

    cpu_threads = Gauge('cpu_threads', 'Number of Logical CPU Threads', registry=registry)
    cpu_threads.set(psutil.cpu_count(logical=True))

    # RAM Metrics
    ram = psutil.virtual_memory()
    ram_total = Gauge('ram_total_gb', 'Total RAM in GB', registry=registry)
    ram_total.set(ram.total / (1024 ** 3))

    ram_used = Gauge('ram_used_gb', 'Used RAM in GB', registry=registry)
    ram_used.set(ram.used / (1024 ** 3))

    ram_percent = Gauge('ram_usage_percent', 'RAM Usage Percentage', registry=registry)
    ram_percent.set(ram.percent)

    # Disk Metrics
    disk = psutil.disk_usage('/')
    disk_total = Gauge('disk_total_gb', 'Total Disk Space in GB', registry=registry)
    disk_total.set(disk.total / (1024 ** 3))

    disk_used = Gauge('disk_used_gb', 'Used Disk Space in GB', registry=registry)
    disk_used.set(disk.used / (1024 ** 3))

    disk_percent = Gauge('disk_usage_percent', 'Disk Usage Percentage', registry=registry)
    disk_percent.set(disk.percent)
    # GPU Metrics
    gpus = GPUtil.getGPUs()
    if gpus:
        for i, gpu in enumerate(gpus):
            gpu_load = Gauge(f'gpu_{i}_load_percent', f'GPU {i} Load Percentage', registry=registry)
            gpu_load.set(gpu.load * 100)

            gpu_memory_used = Gauge(f'gpu_{i}_memory_used_mb', f'GPU {i} Memory Used in MB', registry=registry)
            gpu_memory_used.set(gpu.memoryUsed)

            gpu_memory_total = Gauge(f'gpu_{i}_memory_total_mb', f'GPU {i} Total Memory in MB', registry=registry)
            gpu_memory_total.set(gpu.memoryTotal)

            gpu_temperature = Gauge(f'gpu_{i}_temperature_celsius', f'GPU {i} Temperature in Celsius', registry=registry)
            gpu_temperature.set(gpu.temperature)
    # Push metrics to Prometheus PushGateway
    push_to_gateway(PUSH_GATEWAY_URL, job=JOB_NAME, registry=registry)


def push_metrics():
    try:
        collect_system_metrics()
    except Exception as e:
        print(f"Failed to push metrics: {e}")

scheduler.add_job(id="PushMetricToGateway", func=push_metrics, trigger="interval", seconds=JOB_INTERVAL)


# def run(args):
#     device = torch.device('cuda' if torch.cuda.is_available() and not args.no_cuda else 'cpu')

#     model = Net()
#     if distributed_is_initialized():
#         model.to(device)
#         model = nn.parallel.DistributedDataParallel(model)
#     else:
#         model = nn.DataParallel(model)
#         model.to(device)

#     optimizer = torch.optim.Adam(model.parameters(), lr=args.learning_rate)

#     train_loader = MNISTDataLoader(args.root, args.batch_size, train=True)
#     test_loader = MNISTDataLoader(args.root, args.batch_size, train=False)

#     trainer = Trainer(model, optimizer, train_loader, test_loader, device)
#     trainer.fit(args.epochs, args.save_path)
@app.route("/logs/success")
def success():
    log_success("success message", uuid.uuid4())
    return { "success": True }

@app.route("/logs/error")
def error():
    log_error("error message", uuid.uuid4())
    return { "success": True }

@app.route("/logs/debug")
def debug():
    log_debug("debug message", uuid.uuid4())
    return { "success": True }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend', type=str, default='gloo', help='Name of the backend to use.')
    parser.add_argument('-i',
                        '--init-method',
                        type=str,
                        default='tcp://127.0.0.1:23456',
                        help='URL specifying how to initialize the package.')
    parser.add_argument('-s', '--world-size', type=int, default=1, help='Number of processes participating in the job.')
    parser.add_argument('-r', '--rank', type=int, default=0, help='Rank of the current process.')
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--no-cuda', action='store_true')
    parser.add_argument('-lr', '--learning-rate', type=float, default=1e-3)
    parser.add_argument('--root', type=str, default='data')
    parser.add_argument('--batch-size', type=int, default=128)
    parser.add_argument('--save_path', type=str, default='models/model.pt')
    args = parser.parse_args()
    print(args)


if __name__ == '__main__':
    main()
