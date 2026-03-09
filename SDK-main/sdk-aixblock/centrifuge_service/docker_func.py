import subprocess
import json
import re
import time
import subprocess
import json
import os

class DockerStats:
    def __init__(self, docker_host="http://127.0.0.1:2375"):
        """
        Khởi tạo đối tượng DockerStats với địa chỉ Docker host.
        """
        self.docker_host = docker_host
    
    def run_command(self, command):
        """
        Chạy một lệnh Docker CLI và trả về kết quả dưới dạng JSON.
        
        :param command: Lệnh Docker CLI.
        :return: Kết quả của lệnh dưới dạng JSON.
        """
        try:
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            raise Exception(f"Error running command {e.cmd}: {e.stderr.decode().strip()}")

    def get_system_info(self):
        """
        Lấy thông tin hệ thống từ Docker CLI.
        
        :return: Tổng bộ nhớ hệ thống (bytes) và số lõi CPU.
        """
        command = ["docker", "info", "--format", "{{json .}}"]
        system_info = self.run_command(command)

        total_system_memory = system_info.get('MemTotal', 0)  # Tổng RAM (bytes)
        total_system_cpu_cores = system_info.get('NCPU', 1)  # Số lõi CPU

        return total_system_memory, total_system_cpu_cores

    def get_container_stats(self, container_id):
        """
        Lấy thông tin thống kê tài nguyên của container.
        
        :param container_id: ID hoặc tên của container.
        :return: Thống kê tài nguyên của container.
        """
        command = ["docker", "stats", container_id, "--no-stream", "--format", "{{json .}}"]
        return self.run_command(command)

    def calculate_memory_usage(self, memory_stats):
        """
        Tính toán tỷ lệ phần trăm sử dụng bộ nhớ.
        
        :param memory_stats: Thông tin thống kê bộ nhớ.
        :return: Tỷ lệ phần trăm sử dụng bộ nhớ và dung lượng đã sử dụng.
        """
        used_memory = memory_stats['usage'] - memory_stats['stats'].get('cache', 0)
        available_memory = memory_stats['limit']
        memory_usage_percentage = (used_memory / available_memory) * 100.0 if available_memory > 0 else 0.0
        return memory_usage_percentage, used_memory

    def calculate_cpu_usage(self, cpu_stats, precpu_stats):
        """
        Tính toán tỷ lệ phần trăm sử dụng CPU.
        
        :param cpu_stats: Thông tin thống kê CPU hiện tại.
        :param precpu_stats: Thông tin thống kê CPU trước đó.
        :return: Tỷ lệ phần trăm sử dụng CPU.
        """
        cpu_delta = cpu_stats['cpu_usage']['total_usage'] - precpu_stats['cpu_usage']['total_usage']
        system_cpu_delta = cpu_stats['system_cpu_usage'] - precpu_stats['system_cpu_usage']

        if 'percpu_usage' in cpu_stats['cpu_usage']:
            number_cpus = len(cpu_stats['cpu_usage']['percpu_usage'])
        elif 'online_cpus' in cpu_stats:
            number_cpus = cpu_stats['online_cpus']
        else:
            number_cpus = 1

        cpu_usage_percentage = (cpu_delta / system_cpu_delta) * number_cpus * 100.0 if system_cpu_delta > 0 else 0.0
        return cpu_usage_percentage

    def get_all_containers_stats(self):
        """
        Lấy thông tin thống kê tài nguyên cho tất cả các container.
        
        :return: Danh sách thống kê tài nguyên của tất cả các container.
        """
        command = ["docker", "ps", "-q"]
        container_ids = self.run_command(command)
        return container_ids

    def calculate_total_usage(self):
        """
        Tính tổng dung lượng RAM và CPU mà tất cả các container đang sử dụng.
        """
        total_used_memory = 0
        total_memory_usage_percentage = 0.0
        total_cpu_usage = 0.0
        container_ids = self.get_all_containers_stats()

        for container_id in container_ids:
            try:
                stats = self.get_container_stats(container_id)
                memory_usage, used_memory = self.calculate_memory_usage(stats['memory_stats'])
                cpu_usage = self.calculate_cpu_usage(stats['cpu_stats'], stats['precpu_stats'])

                total_used_memory += used_memory
                total_memory_usage_percentage += memory_usage
                total_cpu_usage += cpu_usage
            except Exception as e:
                print(f"Lỗi khi xử lý container {container_id}: {e}")

        average_memory_usage_percentage = total_memory_usage_percentage / len(container_ids) if container_ids else 0.0

        return total_used_memory, average_memory_usage_percentage, total_cpu_usage

    def calculate_scale_capacity(self, total_system_memory, total_system_cpu_cores, type="ml"):
        """
        Tính toán số lượng container tối đa có thể scale dựa trên tài nguyên hệ thống.
        
        :param total_system_memory: Tổng dung lượng RAM của hệ thống (bytes).
        :param total_system_cpu_cores: Tổng số lõi CPU của hệ thống.
        :return: Số lượng container tối đa có thể scale dựa trên RAM và CPU.
        """
        # Lấy tài nguyên đã sử dụng tổng cộng
        total_used_memory, avg_memory_usage, total_cpu_usage = self.calculate_total_usage()

        if type == "ml":
            memory_usage_per_container = 128 * 1024 * 1024  # Giả định mỗi container dùng 128MB RAM
            cpu_usage_per_container = 1.0  # Giả định mỗi container dùng 1% CPU

        elif type == "platform":
            memory_usage_per_container = 1024 * 1024 * 1024  # Giả định mỗi container dùng 1GB RAM
            cpu_usage_per_container = 50.0  # Giả định mỗi container dùng 50% CPU

        # Tính số lượng container tối đa có thể scale dựa trên RAM
        remaining_memory = total_system_memory - total_used_memory
        max_containers_ram = remaining_memory / memory_usage_per_container if memory_usage_per_container > 0 else 0

        # Tính số lượng container tối đa có thể scale dựa trên CPU
        remaining_cpu = (total_system_cpu_cores * 100.0) - total_cpu_usage  # 100% cho mỗi CPU
        max_containers_cpu = remaining_cpu / cpu_usage_per_container if cpu_usage_per_container > 0 else 0

        # Trả về số lượng container tối đa có thể scale (lấy giá trị nhỏ nhất giữa RAM và CPU)
        return min(max_containers_ram, max_containers_cpu)
    
    def scale_capacity(self, type="ml"):
        """
        Hiển thị số lượng container tối đa có thể scale.
        """
        try:
            # Lấy thông tin hệ thống từ Docker CLI
            total_system_memory, total_system_cpu_cores = self.get_system_info()

            # Tính toán số lượng container tối đa có thể scale
            max_containers = self.calculate_scale_capacity(total_system_memory, total_system_cpu_cores, type)
            print(f"Số lượng container tối đa có thể scale ra được: {int(max_containers)}")

            return int(max_containers)
        except Exception as e:
            print(f"Không thể tính toán số lượng container có thể scale: {e}")

    def display_stats(self, container_id):
        """
        Hiển thị thông tin tài nguyên của container cụ thể và tổng tài nguyên của tất cả các container.
        """
        try:
            stats = self.get_container_stats(container_id)
            memory_usage = self.calculate_memory_usage(stats['memory_stats'])[0]
            cpu_usage = self.calculate_cpu_usage(stats['cpu_stats'], stats['precpu_stats'])

            print(f"Tỷ lệ phần trăm sử dụng bộ nhớ của container {container_id}: {memory_usage:.2f}%")
            print(f"Tỷ lệ phần trăm sử dụng CPU của container {container_id}: {cpu_usage:.2f}%")

            total_memory, avg_memory_usage, total_cpu = self.calculate_total_usage()
            print(f"Tổng dung lượng RAM mà tất cả các container đang sử dụng: {total_memory / (1024 ** 2):.2f} MB")
            print(f"Tỷ lệ phần trăm sử dụng RAM trung bình của tất cả các container: {avg_memory_usage:.2f}%")
            print(f"Tổng tỷ lệ phần trăm sử dụng CPU của tất cả các container: {total_cpu:.2f}%")
            
        except Exception as e:
            print(e)
    
    def display_scale_capacity(self):
        """
        Hiển thị số lượng container tối đa có thể scale.
        """
        try:
            # Lấy thông tin hệ thống từ Docker CLI
            total_system_memory, total_system_cpu_cores = self.get_system_info()
            print(total_system_memory, total_system_cpu_cores)

            # Tính toán số lượng container tối đa có thể scale
            max_containers = self.calculate_scale_capacity(total_system_memory, total_system_cpu_cores)
            print(f"Số lượng container tối đa có thể scale ra được: {int(max_containers)}")
        except Exception as e:
            print(f"Không thể tính toán số lượng container có thể scale: {e}")

def docker_pull(image_name):
    try:
        # Chạy lệnh docker pull từ Python và theo dõi quá trình
        pull_command = ["docker", "pull", image_name]
        process = subprocess.Popen(pull_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        # Đọc và in ra từng dòng trong thời gian thực
        for line in process.stdout:
            print(line, end="")  # In ra quá trình pull
            # Bạn có thể tùy chọn gửi tiến trình này qua websocket hoặc log ra

        # Chờ cho lệnh docker pull hoàn tất
        process.wait()

        if process.returncode == 0:
            message = f"Docker image '{image_name}' pulled successfully."
        else:
            message = f"Failed to pull docker image '{image_name}'."

    except Exception as e:
        message = f"An error occurred while pulling docker image: {str(e)}"

def create_random_port_container():
    try:
        # Chạy lệnh để tạo container nginx với cổng ngẫu nhiên
        process = subprocess.run(
            ["docker", "run", "-d", "-P", "nginx"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        
        container_id = process.stdout.strip()

        # Lấy thông tin về các cổng của container vừa tạo
        process = subprocess.run(
            ["docker", "port", container_id],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )

        port_info = process.stdout.strip()
        random_port = None
        
        # Phân tích kết quả và lấy cổng đã gán
        if port_info:
            for line in port_info.splitlines():
                match = re.match(r'80/tcp -> 0.0.0.0:(\d+)', line)
                if match:
                    random_port = match.group(1)
                    break

        # Dọn dẹp bằng cách xóa container
        subprocess.run(["docker", "stop", container_id], check=True)
        subprocess.run(["docker", "rm", container_id], check=True)

        return random_port

    except subprocess.CalledProcessError as e:
        print(f"Error occurred: {e.stderr.strip()}")
        return None

def docker_service_run(env_dict, service_name, image_name, replicas, endpoint_spec, labels, resources, command):
    env_vars = []

    # Tạo danh sách biến môi trường từ dictionary
    if env_dict:
        for key, value in env_dict.items():
            env_vars.append("--env")
            env_vars.append(f"{key}={value}")
    # Tạo các tham số cho ports theo cấu trúc yêu cầu
    ports = []
    for port in endpoint_spec["ports"]:
        ports.append("--publish")
        ports.append(f"published={port['PublishedPort']},target={port['TargetPort']}")

    # Tạo các tham số cho labels
    label_args = []
    for key, value in labels.items():
        label_args.append("--label")
        label_args.append(f"{key}={value}")

    # Xây dựng lệnh docker service create
    docker_command = [
        "docker", "service", "create",
        "--name", service_name,
        "--mode", "replicated",
        "--replicas", str(replicas),  # Số lượng replicas tách riêng
        "--limit-cpu", resources["limits"]["cpus"],
        "--limit-memory", resources["limits"]["memory"],
    ] + ports + label_args + [
        image_name
    ]

    # Nếu command là một danh sách, thêm từng phần vào lệnh
    if command:
        docker_command += command  # Thêm các tham số từ command vào lệnh

    return docker_command

def get_env(var_name, default):
    return os.getenv(var_name, default)

def run_docker_command(command):
    """Chạy lệnh Docker và trả về kết quả đầu ra."""
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print(f"Có lỗi xảy ra khi chạy lệnh: {' '.join(command)}")
        print("Đầu ra lỗi:", result.stderr)
    return result

def create_postgres_container(network_name):
    container_name = f"aixblock-postgres-{network_name}"

    # Xóa container nếu nó đã tồn tại
    run_docker_command(["docker", "rm", "-f", container_name])
    run_docker_command(["docker", "rmi", "-f", "docker.io/library/postgres"])

    # Kéo hình ảnh postgres mới nhất
    run_docker_command(["docker", "pull", "docker.io/library/postgres:latest"])

    # Chạy container postgres
    run_docker_command([
        "docker", "run", "-d",
        "--name", container_name,
        "--network", network_name,
        "-e", f"POSTGRES_PASSWORD={get_env('POSTGRES_PASSWORD', '@9^xwWA')}",
        "-e", f"POSTGRES_USER={get_env('POSTGRES_USER', 'postgres')}",
        "-e", f"POSTGRES_DB={get_env('POSTGRES_NAME', 'platform_v2')}",
        "-p", "5432",  # Port này sẽ được ánh xạ ra ngoài
        "docker.io/library/postgres:latest"
    ])
    
    time.sleep(10)  # Chờ một chút để PostgreSQL khởi động

    create_database_command = "CREATE DATABASE JupyterHub;"
    
    # Chạy lệnh tạo cơ sở dữ liệu
    exit_code = run_database_command(container_name, create_database_command)
    
    if exit_code == 0:
        print("Tạo cơ sở dữ liệu JupyterHub thành công.")
    else:
        print("Có lỗi xảy ra khi tạo cơ sở dữ liệu JupyterHub.")

    # Tạo cơ sở dữ liệu platform_v2
    create_database_command = "CREATE DATABASE platform_v2;"
    retry_attempts = 5
    retry_delay = 5  

    for attempt in range(1, retry_attempts + 1):
        exit_code = run_database_command(container_name, create_database_command)
        if exit_code == 0:
            print(f'Tạo cơ sở dữ liệu {get_env("POSTGRES_NAME", "platform_v2")} thành công.')
            break
        else:
            print(f"Lỗi khi tạo cơ sở dữ liệu platform_v2 (thử lần {attempt}/{retry_attempts}).")
            if attempt < retry_attempts:
                time.sleep(retry_delay)
            else:
                print("Tạo cơ sở dữ liệu thất bại.")
                return False

    # Lấy cổng công khai
    public_port = get_public_port(container_name)
    return public_port

def run_database_command(container_name, command):
    """Chạy lệnh psql trong container PostgreSQL."""
    psql_command = f"psql -v ON_ERROR_STOP=1 --username={get_env('POSTGRES_USER', 'postgres')} -c \"{command}\""
    result = run_docker_command(["docker", "exec", container_name, "bash", "-c", psql_command])
    return result.returncode

def get_public_port(container_name, port="5432/tcp"):
    """Lấy cổng công khai từ container."""
    result = run_docker_command(["docker", "inspect", container_name])
    if result.returncode == 0:
        container_info = eval(result.stdout)[0]
        return container_info["NetworkSettings"]["Ports"][port][0]["HostPort"]
    return None

def generate_password(length=12):
    """Tạo mật khẩu ngẫu nhiên với chiều dài cho trước."""
    import random
    import string
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(random.choice(characters) for _ in range(length))

def create_minio_container(network_name, user_id=None):
    container_name = f"aixblock-minio-{network_name}"

    # Xóa container nếu nó đã tồn tại
    run_docker_command(["docker", "rm", "-f", container_name])
    # run_docker_command(["docker", "rmi", "-f", "quay.io/minio/minio"])

    # Kéo hình ảnh MinIO
    run_docker_command(["docker", "pull", "quay.io/minio/minio"])

    # Lấy thông tin người dùng
    minio_user_email = "admin@wow-ai.com"
    minio_user_username = "admin"
    minio_password = generate_password()

    # Nếu user_id không None, lấy thông tin người dùng từ cơ sở dữ liệu (bỏ qua phần này nếu không cần)
    # if user_id is not None:
    #     user = User.objects.filter(id=user_id).first()
    #     minio_user_email = user.email if user and user.email else minio_user_email
    #     minio_user_username = user.username if user and user.username else minio_user_username

    # Chạy container MinIO với cổng động
    run_docker_command([
        "docker", "run", "-d",
        "--name", container_name,
        "--network", network_name,
        "-p", "9000",  # Port API (dùng cổng động)
        "-p", "9001",  # Port UI (dùng cổng động)
        "-e", f"MINIO_ROOT_USER={minio_user_username}",
        "-e", f"MINIO_ROOT_PASSWORD={minio_password}",
        "quay.io/minio/minio",
        "server", "/data", "--console-address", ":9001"
    ])

    # Lấy thông tin cổng đã cấp phát
    # Dùng lệnh docker port để lấy cổng đã cấp phát
    output = run_docker_command(["docker", "port", container_name])
    port_output = output.stdout
    
    # Phân tích kết quả để lấy cổng công khai
    public_ports = {}
    for line in port_output.splitlines():
        port_mapping = line.split("->")
        if len(port_mapping) == 2:
            container_port = port_mapping[0].strip()
            host_port = port_mapping[1].strip().split(":")[-1]  # Lấy cổng xuất bản
            public_ports[container_port] = host_port

    public_port_9000 = public_ports.get("9000/tcp")
    public_port_9001 = public_ports.get("9001/tcp")

    # # Cấu hình MinIO client
    # run_docker_command([
    #     "docker", "exec", container_name,
    #     "mc", "alias", "set", f"http://localhost:9000", 
    #     "oeqNGzCNEjw21q66jX6G", "ZCGAQuLnfEREvGQhGA2N6XbGCUNTNpQNkOvTruD7",
    #     # get_env("MINIO_ROOT_USER", minio_user_username), 
    #     # get_env("MINIO_ROOT_PASSWORD", minio_password), 
    #     "--api", "s3v4", "--path", "auto"
    # ])

    # # Thêm người dùng vào MinIO
    # run_docker_command([
    #     "docker", "exec", container_name,
    #     "mc", "admin", "user", "add", "myminio",
    #     get_env("MINIO_ROOT_USER", minio_user_username),
    #     get_env("MINIO_ROOT_PASSWORD", minio_password)
    # ])

    return public_port_9001, minio_user_username, minio_password

def create_redis(network_name):
    container_name = f"redis-{network_name}"

    # Kéo hình ảnh Redis
    run_docker_command(["docker", "pull", "redis"])

    # Xóa container nếu nó đã tồn tại
    run_docker_command(["docker", "rm", "-f", container_name])

    # Chạy container Redis
    run_docker_command([
        "docker", "run", "-d",
        "--name", container_name,
        "--network", network_name,
        "-p", "6379:6379",  # Port
        "redis/redis-stack-server:latest"
    ])

    return 6379    

def deploy_stack(yml_file, stack_name):
    # Tạo lệnh docker stack deploy
    command = f'docker stack deploy -c {yml_file} {stack_name}'
    try:
        result = subprocess.run(command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("Stack deployed successfully:", result.stdout.decode())
    except subprocess.CalledProcessError as e:
        print("Error deploying stack:", e.stderr.decode())

def create_network(network_name):
    command = f'docker network create {network_name}'
    try:
        result = subprocess.run(command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print(f"Network '{network_name}' created successfully.")
        return result.stdout.decode().strip()  # Trả về thông tin mạng
    except subprocess.CalledProcessError as e:
        if "network with name" in e.stderr.decode():
            print(f"Network '{network_name}' already exists.")
            return network_name  # Trả về tên mạng nếu đã tồn tại
        else:
            print("Error creating network:", e.stderr.decode())
            return None
        
def run_scale_service():
    # Kéo hình ảnh cho các dịch vụ cần thiết
    images = [
        "jcwimer/docker-swarm-autoscaler",
        "prom/prometheus",
        "google/cadvisor"
    ]
    
    for image in images:
        command = f'docker pull {image}'
        try:
            result = subprocess.run(command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            print(f"Image pulled successfully: {image}")
        except subprocess.CalledProcessError as e:
            print(f"Error pulling image {image}:", e.stderr.decode())
    
    deploy_stack("swarm-autoscaler-stack.yml", 'autoscaler')

def create_platform_container(
    user_email, user_username, client, ip_address, client_id, client_secret, token, network_name, postgres_port, minio_user, minio_password, minio_port, rever_address, user_id=None, max_containers=1
):
    container_name = f"aixblock-platform-{network_name}"
    run_docker_command(["docker", "rm", "-f", container_name])

    # Lấy thông tin từ cơ sở dữ liệu
    service_install = "aixblock/platform"
    
    image = f"aixblock/platform:latest"
    # if service_install:
    #     image = f"{service_install.image}:{service_install.version}"

    run_docker_command(["docker", "pull", image])


    password = generate_password()

    env_dict = {
        "MQTT_INTERNAL_SERVER": "172.17.0.1",
        "MQTT_SERVER": "172.17.0.1",
        "AXB_PUBLIC_PORT": 8081,
        "POSTGRES_HOST": "172.17.0.1",
        "POSTGRES_PORT": postgres_port,
        "AXB_PUBLIC_SSL_PORT": 8081,
        "POSTGRES_PASSWORD": get_env("POSTGRES_PASSWORD", "@9^xwWA"),
        "POSTGRES_NAME": "platform_v2",
        "POSTGRES_USER": get_env("POSTGRES_USER", "postgres"),
        "ADMIN_EMAIL": user_email,
        "ADMIN_USERNAME": user_username,
        "ADMIN_PASSWORD": password,
        "OAUTH_CLIENT_ID": client_id,
        "OAUTH_CLIENT_SECRET": client_secret,
        "OAUTH_TOKEN_URL": "https://app.aixblock.io",
        "OAUTH_AUTHORIZE_URL": "https://app.aixblock.io/o/authorize",
        "OAUTH_API_BASE_URL": "https://app.aixblock.io",
        "OAUTH_REDIRECT_URL": f"http://{ip_address}:8081/oauth/login/callback",
        "MASTER_NODE": "https://app.aixblock.io",
        "MASTER_TOKEN": token,
        "NOTEBOOK_URL": f"http://{ip_address}:8100/",
        "NOTEBOOK_TOKEN": "639922e8a39e41e7add2d6ac4f45c314",
        "MINIO_API_URL": f"172.17.0.1:{minio_port}",
        "MINIO_USER": minio_user,
        "MINIO_PASSWORD": minio_password,
        "ASSETS_CDN": "",
        "SESSION_REDIS_PORT": 6379,
        "SESSION_REDIS_HOST": "172.17.0.1",
        "HOST_IP": f"{ip_address}",
        "INSTALL_TYPE": "SELF-HOST",
        "REVERSE_ADDRESS": rever_address
    }

    print(env_dict)

    if not postgres_port:
        env_dict["DJANGO_DB"] = "sqlite"

    try:
        published_port_8081 = create_random_port_container(client)
        published_port_8080 = create_random_port_container(client)
    except Exception as e:
        published_port_8081 = 8585
        published_port_8080 = 8586

    endpoint_spec = {
        "ports": [
            {"Protocol": "tcp", "PublishedPort": published_port_8081, "TargetPort": 8081},
            {"Protocol": "tcp", "PublishedPort": published_port_8080, "TargetPort": 8080},
        ]
    }

    labels = {"swarm.autoscale": "true", "swarm.autoscale.min": "1", "swarm.autoscale.max": "2"}
    resources = {"limits": {"cpus": "0.50", "memory": "512M"}}
    command = ["sh", "/aixblock/deploy/run-platform.sh"]
    
    docker_command = docker_service_run(env_dict, container_name, image, "1", endpoint_spec, labels, resources, command)
    
    try:
        process = subprocess.run(docker_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if process.returncode == 0:
            print(f"Service {container_name} created successfully.")
            print("Service ID:", process.stdout.strip())
        else:
            print(f"Failed to create service {container_name}: {process.stderr.strip()}")
    except Exception as e:
        print(f"Error occurred: {str(e)}")

    time.sleep(120)  # wait 2 minutes for platform to run

    # Lấy thông tin dịch vụ
    service_info_command = f'docker service inspect {container_name}'
    try:
        service_info_result = subprocess.run(service_info_command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        service_info = service_info_result.stdout.decode()

        # Chuyển đổi thông tin dịch vụ từ JSON string sang dictionary
        service_info_dict = json.loads(service_info)

        # Kiểm tra xem dịch vụ có tồn tại không
        if service_info_dict:
            # Lấy thông tin cổng từ EndpointSpec
            endpoint_spec = service_info_dict[0]["Spec"]["EndpointSpec"]
            ports_info = endpoint_spec["Ports"]

            # Lấy public port cho TargetPort 8081
            public_port_8081 = next((port["PublishedPort"] for port in ports_info if port["TargetPort"] == 8081), None)
            public_port_8080 = next((port["PublishedPort"] for port in ports_info if port["TargetPort"] == 8080), None)

            print(f"Public port for TargetPort 8081: {public_port_8081}")
            print(f"Public port for TargetPort 8080: {public_port_8080}")
        else:
            print("Service not found.")

    except subprocess.CalledProcessError as e:
        print("Error retrieving service info:", e.stderr.decode())

    # Kiểm tra giá trị của public_port
    if public_port_8081 is not None:
        print(f"Public port for service: {public_port_8081}")
    else:
        print("Could not determine public port.")

    return public_port_8081, user_email, password

def create_platfrom(network_name, user_id, user_email, user_username, client, ip_address, client_id, client_secret, token, rever_address):
    try:
        run_docker_command(["systemctl", "start", "docker"])
    except Exception as e:
        print(f"Failed to start Docker service: {e}")
    
    run_scale_service()

    create_network(network_name)
    postgres_port = create_postgres_container(network_name)
    
    minio_port, minio_user_username, minio_password = create_minio_container(network_name, user_id)

    try:
        redis_port = create_redis(network_name)
        print(f"Redis is running on port {redis_port}")
    except Exception as e:
        print(f"Failed to create Redis container: {e}")

    create_platform_container(
        user_email, user_username, client, ip_address, client_id, 
        client_secret, token, network_name, postgres_port, minio_user_username, minio_password, minio_port, 
        rever_address, user_id, max_containers=1)

