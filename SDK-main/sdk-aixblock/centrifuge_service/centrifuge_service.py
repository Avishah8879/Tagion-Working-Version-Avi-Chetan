import asyncio
import json
import logging
import base64
import hmac
import hashlib
import requests
import sys
import subprocess
from centrifuge.exceptions import ClientDisconnectedError

from centrifuge import (
    CentrifugeError,
    Client,
    ClientEventHandler,
    ConnectedContext,
    ConnectingContext,
    DisconnectedContext,
    ErrorContext,
    JoinContext,
    LeaveContext,
    PublicationContext,
    SubscribedContext,
    SubscribingContext,
    SubscriptionErrorContext,
    UnsubscribedContext,
    SubscriptionEventHandler,
    ServerSubscribedContext,
    ServerSubscribingContext,
    ServerUnsubscribedContext,
    ServerPublicationContext,
    ServerJoinContext,
    ServerLeaveContext,
)
import threading
import os
import binascii

from server_info import get_system_info, get_system
from docker_func import docker_pull, docker_service_run, create_platfrom

CENTRIFUGE_URL = "wss://rt.aixblock.io/centrifugo/connection/websocket"
CENTRIFUGE_SECRET = os.environ.get("CENTRIFUGE_SECRET", "d0a70289-9806-41f6-be6d-f4de5fe298fb")
CENTRIFUGE_TOPIC_PREFIX = os.environ.get("CENTRIFUGE_TOPIC_PREFIX", "")
HOST_NAME = os.getenv("HOST_NAME", "https://app.aixblock.io")
TOKEN = os.getenv("TOKEN", "3cf7af3b5e87cd8674c548689ffa53561a2a8388")

# HOST_NAME = "http://127.0.0.1:8080"
# TOKEN = "f81b54e7b72cb6dc7e0c4367de3b8d8a59b6a093"

if CENTRIFUGE_TOPIC_PREFIX == "":
    if HOST_NAME == "":
        CENTRIFUGE_TOPIC_PREFIX = "prefix/"
    else:
        hostname_hash = str(hex(binascii.crc32(HOST_NAME.encode("utf-8"))))
        CENTRIFUGE_TOPIC_PREFIX = (hostname_hash[0:16] if len(hostname_hash) > 16 else hostname_hash) + "/"


CENTRIFUGE_API = os.environ.get("CENTRIFUGE_API", "https://rt.aixblock.io/centrifugo/api")
CENTRIFUGE_API_KEY = os.environ.get("CENTRIFUGE_API_KEY", "ee5f81f5-0f68-48c7-a8e3-d790d92e0fd4")

client_cache = {}

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # Đặt mức logging

# Tạo handler để ghi log vào file
file_handler = logging.FileHandler('app.log')
file_handler.setLevel(logging.DEBUG)  # Đặt mức logging cho handler

# Tạo formatter và thêm nó vào handler
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

# Thêm handler vào logger
logger.addHandler(file_handler)


def base64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def generate_centrifuge_jwt(user, channel=""):
    """Generate JWT token."""
    hmac_secret = CENTRIFUGE_SECRET
    header = {"typ": "JWT", "alg": "HS256"}
    payload = {"sub": user.__str__()}
    if channel:
        payload["channel"] = channel
    encoded_header = base64url_encode(json.dumps(header).encode("utf-8"))
    encoded_payload = base64url_encode(json.dumps(payload).encode("utf-8"))
    signature_base = encoded_header + b"." + encoded_payload
    signature = hmac.new(
        hmac_secret.encode("utf-8"), signature_base, hashlib.sha256
    ).digest()
    encoded_signature = base64url_encode(signature)
    jwt_token = encoded_header + b"." + encoded_payload + b"." + encoded_signature
    return jwt_token.decode("utf-8")


async def get_client_token() -> str:
    return generate_centrifuge_jwt("11")


async def get_subscription_token(channel: str) -> str:
    return generate_centrifuge_jwt("11", channel)


def publish_message(channel, data, prefix=True, **kwargs):
    def p():
        topic = channel
        if prefix: 
            topic = CENTRIFUGE_TOPIC_PREFIX + channel
        r = requests.post(
            CENTRIFUGE_API + "/publish",
            headers={"X-API-Key": CENTRIFUGE_API_KEY},
            data=json.dumps({"channel": topic, "data": data}),
        )

        if r.ok:
            print(
                "Published message to Centrifuge channel: " + channel
            )
            logging.log(
                logging.INFO, "Published message to Centrifuge channel: " + channel
            )
        else:
            logging.log(
                logging.INFO,
                "Failed to publish message to Centrifuge channel: " + channel,
            )
            logging.log(logging.DEBUG, "-> Payload: " + json.dumps(data))

    t = threading.Thread(target=p, args=list())
    t.start()
    return t


def setup_client(user_id, channel_log, stop_event, host_name=None, token=None):
    client = Client(
        "wss://rt.aixblock.io/centrifugo/connection/websocket",
        events=ClientEventLoggerHandler(stop_event),
        get_token=get_client_token,
        use_protobuf=False,
    )

    sub = client.new_subscription(
        channel_log,
        events=SubscriptionEventLoggerHandler(
           stop_event,
           user_id,
           host_name,
           token,
           channel_log
        ), 
    )
    sub.events.sub = sub
    sub.events.client = client
    return client, sub


class ClientEventLoggerHandler(ClientEventHandler):
    def __init__(self, stop_event):
        self.stop_event = stop_event

    async def on_connecting(self, ctx: ConnectingContext) -> None:
        logger.info("connecting: %s", ctx)

    async def on_connected(self, ctx: ConnectedContext) -> None:
        logger.info("connected: %s", ctx)

    async def on_disconnected(self, ctx: DisconnectedContext) -> None:
        logger.info("disconnected: %s", ctx)
        self.stop_event.set()

    async def on_error(self, ctx: ErrorContext) -> None:
        logger.error("client error: %s", ctx)
        self.stop_event.set()

    async def on_subscribed(self, ctx: ServerSubscribedContext) -> None:
        logger.info("subscribed server-side sub: %s", ctx)

    async def on_subscribing(self, ctx: ServerSubscribingContext) -> None:
        logger.info("subscribing server-side sub: %s", ctx)

    async def on_unsubscribed(self, ctx: ServerUnsubscribedContext) -> None:
        logger.info("unsubscribed from server-side sub: %s", ctx)

    async def on_publication(self, ctx: ServerPublicationContext) -> None:
        logger.info("publication from server-side sub: %s", ctx.pub.data)
        await handle_message(ctx.pub.data)

    async def on_join(self, ctx: ServerJoinContext) -> None:
        logger.info("join in server-side sub: %s", ctx)

    async def on_leave(self, ctx: ServerLeaveContext) -> None:
        logger.info("leave in server-side sub: %s", ctx)


async def handle_message(message):
    """Callback function to handle messages."""
    logger.info(f"Received message: {message}")


async def reconnect_client(client, max_retries=3, delay=5):
    for attempt in range(max_retries):
        try:
            await client.connect()
            logger.info("Reconnected to Centrifuge server")
            return client
        except Exception as e:
            logging.error(f"Reconnect attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(delay)
    raise RuntimeError(
        "Failed to reconnect to Centrifuge server after multiple attempts"
    )


async def publish_with_retry(sub, data, retries=3):
    for attempt in range(retries):
        try:
            await sub.publish(data=data)
            break
        except CentrifugeError as e:
            logging.error(f"Publish attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                await asyncio.sleep(2)
            else:
                raise


async def graceful_shutdown(client):
    try:
        await client.disconnect()
    except Exception as e:
        logging.error(f"Error during disconnection: {e}")


class SubscriptionEventLoggerHandler(SubscriptionEventHandler):

    def __init__(self,  stop_event, user_id, host_name, token, channel_log=None):
        self.stop_event = stop_event
        self.last_message_time = asyncio.get_event_loop().time()
        self.user_id = user_id
        self.done_received = False
        self.channel_log = channel_log
        if host_name:
            self.host_name = host_name
        else:
            self.host_name = HOST_NAME
        
        if token:
            self.token = token
        else:
            self.token = TOKEN

    async def on_subscribing(self, ctx: SubscribingContext) -> None:
        logging.info("subscribing: %s", ctx)

    async def on_subscribed(self, ctx: SubscribedContext) -> None:
        logging.info("subscribed: %s", ctx)

    async def on_unsubscribed(self, ctx: UnsubscribedContext) -> None:
        logging.info("unsubscribed: %s", ctx)

    async def on_publication(self, ctx: PublicationContext) -> None:
        try:
            logger.info("publication: %s", ctx.pub.data)
            result = ctx.pub.data
            if result:
                self.last_message_time = asyncio.get_event_loop().time()
                if result.get("type") == "GET_INFO":
                    info_system = get_system_info()
                    logger.info("info_system", info_system)
                    
                    publish_message(
                        channel=self.channel_log, 
                        data={"type": "SERVER_INFO", "message": info_system},
                        prefix=False
                    )
                
                if result.get("type") == "GET_SYSTEM":
                    info_system = get_system()
                    logger.info("info_system", info_system)
                    publish_message(
                        channel=f"prefix/user-notification/{self.user_id}", 
                        data={"type": "SUCCESS", "message": info_system},
                        prefix=False
                    )
                
                if result.get("type") == "CUDA_INFO":
                    try:
                        from cuda_cores import get_cuda_info
                        info_cuda = get_cuda_info()
                        
                    except:
                        info_cuda = "This compute have not any gpu"

                    publish_message(
                            channel=f"prefix/user-notification/{self.user_id}", 
                            data={"type": "SERVER_INFO", "message": info_cuda},
                            prefix=False
                        )
                
                if result.get("type") == "DOCKER_PULL":
                    image_name = result.get("data")  # Đảm bảo rằng trong payload có trường "image" để lấy tên image cần pull
                    if image_name:
                        docker_pull(image_name)
                    else:
                        message = "No image specified to pull."

                    # Gửi thông điệp sau khi pull docker
                    publish_message(
                        channel=f"prefix/user-notification/{self.user_id}",
                        data={"type": "DOCKER_PULL", "message": message},
                        prefix=False
                    )
                
                if result.get("type") == "DOCKER_SERVICE_INIT":
                    try:
                        # Sử dụng lệnh systemctl để khởi động Docker service
                        process = subprocess.run(["sudo", "systemctl", "start", "docker"], check=True)
                        print("Docker service started successfully.")
                    except subprocess.CalledProcessError as e:
                        print(f"Failed to start Docker service: {e}")
                
                if result.get("type") == "DOCKER_RUN":
                    env_vars = []
                    data = result.get("data")
                    env_dict = data.get("env_dict")
                    container_name = data.get("container_name")
                    image_name = data.get("image_name")
                    
                    for key, value in env_dict.items():
                        env_vars.append("-e")
                        env_vars.append(f"{key}={value}")
                    
                    # Xây dựng lệnh docker run với các biến môi trường
                    docker_command = [
                        "docker", "run", "-d", "--name", container_name
                    ] + env_vars + [image_name]
                    
                    # In ra lệnh để kiểm tra
                    print("Docker command:", ' '.join(docker_command))

                    try:
                        # Chạy lệnh docker run
                        process = subprocess.run(docker_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                        
                        if process.returncode == 0:
                            print(f"Container {container_name} is started successfully.")
                            print("Container ID:", process.stdout)
                        else:
                            print(f"Failed to start container {container_name}: {process.stderr}")
                    except Exception as e:
                        print(f"Error occurred: {str(e)}")
                
                if result.get("type") == "DOCKER_SERVICE_RUN":
                    data = result.get("data")
                    if data.get("type") == "platform":
                        create_platfrom("1", "admin@wow-ai.com", "phutq", "1", "1", "1", "1", "1", "1", "1")
                    # env_dict = data.get("env_dict")
                    # service_name = data.get("service_name")
                    # image_name = data.get("image_name")
                    # replicas = data.get("mode", {"Replicated": {"Replicas": 1}})["Replicated"]["Replicas"]
                    # endpoint_spec = data.get("endpoint_spec", {"ports": []})
                    # labels = data.get("labels", {"swarm.autoscale": "true", "swarm.autoscale.min": "1", "swarm.autoscale.max": "2"})
                    # resources = data.get("resources", {"limits": {"cpus": "0.50", "memory": "512M"}})
                    # command = data.get("command", [])

                    # docker_pull(image_name)

                    # # In ra lệnh để kiểm tra
                    # logger.info("Docker command: %s", ' '.join(docker_command))

                    # docker_service_run(env_dict, service_name, image_name, replicas, endpoint_spec, labels, resources, command)
                    # # Thiết lập biến môi trường DOCKER_HOST
                    # # os.environ["DOCKER_HOST"] = "tcp://124.156.105.187:4243"
                    # try:
                    #     # Sử dụng lệnh systemctl để khởi động Docker service
                    #     process = subprocess.run(["systemctl", "start", "docker"], check=True)
                    #     logger.info("Docker service started successfully.")
                    # except Exception as e:
                    #     print(f"Failed to start Docker service: {e}")

                    # try:
                    #     # Chạy lệnh docker service create
                    #     process = subprocess.run(docker_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                    #     if process.returncode == 0:
                    #         logger.info(f"Service {service_name} created successfully.")
                    #         logger.info("Service ID:", process.stdout.strip())
                    #     else:
                    #         print(f"Failed to create service {service_name}: {process.stderr.strip()}")
                    # except Exception as e:
                    #     print(f"Error occurred: {str(e)}")

                # if result.get("type") == "Done" or result.get("type") == "DOCKER":
                #     self.done_received = True
                #     await self.client.disconnect()
                


                # url = f"{self.host_name}/api/compute_marketplace/compute/selfhost/process-self-host/"
                # payload = {
                #     "result": result,
                #     "uuid": self.user_id,
                #     "channel": self.sub.channel
                # }
                
                # headers = {
                #     'accept': 'application/json',
                #     'Authorization': f'Token {self.token}'
                # }

                # response = requests.post(url, headers=headers, json=payload) 
                
                # print(response.status_code)
                
        except Exception as e:
            print(e)

    async def on_join(self, ctx: JoinContext) -> None:
        logging.info("join: %s", ctx)

    async def on_leave(self, ctx: LeaveContext) -> None:
        logging.info("leave: %s", ctx)

    async def on_error(self, ctx: SubscriptionErrorContext) -> None:
        logging.error("subscription error: %s", ctx)
        self.stop_event.set()

    async def publish_with_retry(self, data, retries=1):
        for attempt in range(retries):
            try:
                await self.sub.publish(data=data, timeout=120)
                break
            except ClientDisconnectedError as e:
                logging.error("Publish attempt %d failed due to client disconnection: %s", attempt + 1, e)
                await self.reconnect_or_retry()
            except Exception as e:
                logging.error("Publish attempt %d failed: %s", attempt + 1, e)
                if attempt < retries - 1:
                    await asyncio.sleep(2)
                else:
                    raise

    async def reconnect_or_retry(self):
        try:
            await self.client.connect()  # Reconnect the client
            print("Reconnected to Centrifuge server")
        except Exception as e:
            logging.error("Reconnection attempt failed: %s", e)

    async def check_for_inactivity(self):
        while not self.stop_event.is_set() and not self.done_received:
            await asyncio.sleep(150)  # Check every 60 seconds
            current_time = asyncio.get_event_loop().time()
            if current_time - self.last_message_time > 300:  # 5 minutes
                publish_message(
                    channel=f"prefix/user-notification/{self.user_id}", 
                    data={
                        "type": "Danger",
                        "message": "No messages received on the channel in the last 5 minutes."
                    },
                    prefix=False
                )

def is_client_connected(client):
    try:
        client._check_state()
        return True
    except Exception:
        return False

def run_centrifuge(user_id, channel, host_name=None, token=None):
    stop_event = asyncio.Event()
    cache_key = f"{user_id}_{channel}"

    async def main():
        client, sub = setup_client(user_id, channel, stop_event, host_name, token)
        client_cache[cache_key] = client

        asyncio.create_task(sub.events.check_for_inactivity())
        
        try:
            await reconnect_client(client)
            await sub.subscribe()
            # Wait for the stop_event to be set
            await stop_event.wait()
        except asyncio.CancelledError:
            logging.info("Shutting down...")
        # finally:
        #     await graceful_shutdown(client)

    def run():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            loop.run_until_complete(main())
        except Exception as e:
            print(f"Error in centrifuge run: {e}")
        finally:
            loop.stop()
            loop.close()

    if cache_key in client_cache:
        is_connected = is_client_connected(client_cache[cache_key])
        if is_connected:
            print("Connected")
            return stop_event
        
    print("Preparing connected")
    run()


def stop_centrifuge(stop_event):
    stop_event.set()

# Lấy tham số từ môi trường
if __name__ == "__main__":
    logger.info("Arguments received: %s", sys.argv)  # Sử dụng logger để ghi log
    if len(sys.argv) < 5:
        logger.error("Not enough arguments provided.")
        sys.exit(1)

    user_id = sys.argv[1]
    channel = sys.argv[2]
    host_name = sys.argv[3]
    token = sys.argv[4]

    run_centrifuge(user_id, channel, host_name, token) 