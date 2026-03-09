#model_marketplace.config
# {"token_length": "4018", "accuracy": "70", "precision": "fp16", "sampling_frequency:": "44100", "mono": true, "fps": "74", "resolution": "480", "image_width": "1080", "image_height": "1920", "framework": "transformers", "dataset_format": "llm", "dataset_sample": "[id on s3]", "weights": [
#     {
#       "name": "DeepSeek-V3",
#       "value": "deepseek-ai/DeepSeek-V3",
#       "size": 20,
#       "paramasters": "685B",
#       "tflops": 14, 
#       "vram": 20,
#       "nodes": 10
#     },
# {
#       "name": "DeepSeek-V3-bf16",
#       "value": "opensourcerelease/DeepSeek-V3-bf16",
#       "size": 1500,
#       "paramasters": "684B",
#       "tflops": 80, 
#       "vram": 48,
#       "nodes": 10
#     }
#   ], "cuda": "11.4", "task":["text-generation", "text-classification", "text-summarization", "text-ner", "question-answering"]}
import torch
import numpy as np
import os
import pathlib
import cv2
import tempfile
import logging

from tqdm import tqdm
# from transformers import pipeline
from typing import List, Dict, Optional
from uuid import uuid4
# from label_studio_ml.model import LabelStudioMLBase
from aixblock_ml.model import AIxBlockMLBase
# from label_studio_ml.response import ModelResponse
# from label_studio_sdk._extensions.label_studio_tools.core.utils.io import get_local_path
# from label_studio_sdk.label_interface.objects import PredictionValue
from PIL import Image
# from sam2.build_sam import build_sam2_video_predictor
from inference.models import YOLOWorld
from video import (
    generate_file_name,
    calculate_end_frame_index,
    create_directory,
    remove_files_older_than
)
from efficient_sam import load, inference_with_boxes
from gradio_webrtc import WebRTC
from twilio.rest import Client

logger = logging.getLogger(__name__)


DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
EFFICIENT_SAM_MODEL = load(device=DEVICE)
YOLO_WORLD_MODEL = YOLOWorld(model_id="yolo_world/l")
# SEGMENT_ANYTHING_2_REPO_PATH = os.getenv('SEGMENT_ANYTHING_2_REPO_PATH', 'segment-anything-2')
# MODEL_CONFIG = os.getenv('MODEL_CONFIG', 'sam2_hiera_l.yaml')
# MODEL_CHECKPOINT = os.getenv('MODEL_CHECKPOINT', 'sam2_hiera_large.pt')
# MAX_FRAMES_TO_TRACK = int(os.getenv('MAX_FRAMES_TO_TRACK', 10))

# if DEVICE == 'cuda':
#     # use bfloat16 for the entire notebook
#     torch.autocast(device_type="cuda", dtype=torch.bfloat16).__enter__()

#     if torch.cuda.get_device_properties(0).major >= 8:
#         # turn on tfloat32 for Ampere GPUs (https://pytorch.org/docs/stable/notes/cuda.html#tensorfloat-32-tf32-on-ampere-devices)
#         torch.backends.cuda.matmul.allow_tf32 = True
#         torch.backends.cudnn.allow_tf32 = True

device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')
from collections import defaultdict
import cv2
import numpy as np
from ultralytics import YOLO

device = 'cuda' if torch.cuda.is_available() else 'cpu'
model = YOLO("yolo11m.pt").to(device)

# build path to the model checkpoint
# sam2_checkpoint = str(pathlib.Path(__file__).parent / "checkpoints" / MODEL_CHECKPOINT)
# predictor = build_sam2_video_predictor(MODEL_CONFIG, sam2_checkpoint, device=device)


# manage cache for inference state
# TODO: make it process-safe and implement cache invalidation
# _predictor_state_key = ''
# _inference_state = None

# def get_inference_state(video_dir):
#     global _predictor_state_key, _inference_state
#     if _predictor_state_key != video_dir:
#         _predictor_state_key = video_dir
#         _inference_state = predictor.init_state(video_path=video_dir)
#     return _inference_state

from typing import List, Dict, Optional
from aixblock_ml.model import AIxBlockMLBase
import torch.distributed as dist
import os
import torch
import os
import subprocess
import random
import asyncio
import logging
import logging
import base64
import hmac
import json
import hashlib
import zipfile
import subprocess
import shutil
import threading
import requests
import time
from dashboard import promethus_grafana
from centrifuge import CentrifugeError, Client, ClientEventHandler, SubscriptionEventHandler

os.environ["CUDA_DEVICE_ORDER"]="PCI_BUS_ID"   # see issue #152
os.environ["CUDA_VISIBLE_DEVICES"]="0"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', handlers=[
    logging.FileHandler("{0}/{1}.log".format("logs", "sam-llm")),
    logging.StreamHandler()
])

try:
    account_sid = "AC10d8927d012a31a1f5b1696d2e323a4b"
    auth_token = "7ca8d300f9850ddba5919c2ef4df2648"

    if account_sid and auth_token:
        client = Client(account_sid, auth_token)

        token = client.tokens.create()

        rtc_configuration = {
            "iceServers": token.ice_servers,
            "iceTransportPolicy": "relay",
        }
    else:
        rtc_configuration = None
except:
    rtc_configuration = None
    
def base64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")

def generate_jwt(user, channel=""):
    """Note, in tests we generate token on client-side - this is INSECURE
    and should not be used in production. Tokens must be generated on server-side."""
    hmac_secret = "d0a70289-9806-41f6-be6d-f4de5fe298fb"  # noqa: S105 - this is just a secret used in tests.
    header = {"typ": "JWT", "alg": "HS256"}
    payload = {"sub": user}
    if channel:
        # Subscription token
        payload["channel"] = channel
    encoded_header = base64url_encode(json.dumps(header).encode("utf-8"))
    encoded_payload = base64url_encode(json.dumps(payload).encode("utf-8"))
    signature_base = encoded_header + b"." + encoded_payload
    signature = hmac.new(hmac_secret.encode("utf-8"), signature_base, hashlib.sha256).digest()
    encoded_signature = base64url_encode(signature)
    jwt_token = encoded_header + b"." + encoded_payload + b"." + encoded_signature
    return jwt_token.decode("utf-8")

# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
# )
# cf_logger = logging.getLogger("centrifuge")
# cf_logger.setLevel(logging.DEBUG)

async def get_client_token() -> str:
    return generate_jwt("42")

async def get_subscription_token(channel: str) -> str:
    return generate_jwt("42", channel)

class ClientEventLoggerHandler(ClientEventHandler):
    async def on_connected(self, ctx):
        logging.info("Connected to server")

class SubscriptionEventLoggerHandler(SubscriptionEventHandler):
    async def on_subscribed(self, ctx):
        logging.info("Subscribed to channel")

def setup_client(channel_log):
    client = Client(
        "wss://rt.aixblock.io/centrifugo/connection/websocket",
        events=ClientEventLoggerHandler(),
        get_token=get_client_token,
        use_protobuf=False,
    )

    sub = client.new_subscription(
        channel_log,
        events=SubscriptionEventLoggerHandler(),
        # get_token=get_subscription_token,
    )

    return client, sub

async def send_log(sub, log_message):
    try:
        await sub.publish(data={"log": log_message})
    except CentrifugeError as e:
        logging.error("Error publish: %s", e)

# def log_training_progress(log_message):
#     client.disconnect()  # Đóng kết nối

async def log_training_progress(sub, log_message):
    await send_log(sub, log_message)

def run_train(command, channel_log="training_logs"):
    def run():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            client, sub = setup_client(channel_log)
            async def main():
                await client.connect()
                await sub.subscribe()
                await log_training_progress(sub, "Training started")
                log_file_path = "logs/llm-ddp.log"
                last_position = 0  # Vị trí đã đọc đến trong file log
                await log_training_progress(sub, "Training training")
                promethus_grafana.promethus_push_to("training")
                
                while True:
                    try:
                        current_size = os.path.getsize(log_file_path)
                        if current_size > last_position:
                            with open(log_file_path, "r") as log_file:
                                log_file.seek(last_position)
                                new_lines = log_file.readlines()
                                # print(new_lines)
                                for line in new_lines:
                                    print("--------------" ,f"{line.strip()}")
                        #             # Thay thế đoạn này bằng code để gửi log
                                    await log_training_progress(sub, f"{line.strip()}")
                            last_position = current_size  

                        time.sleep(5)
                    except Exception as e:
                        print(e)

                promethus_grafana.promethus_push_to("finish")
                await log_training_progress(sub, "Training completed")
                await client.disconnect()
                loop.stop()

            try:
                loop.run_until_complete(main())
            finally:
                loop.close()  # Đảm bảo vòng lặp được đóng lại hoàn toàn
    
        except Exception as e:
            print(e)

    thread_start = threading.Thread(target=run)
    thread_start.start()
    subprocess.run(command, shell=True)
    # try:
    #     promethus_grafana.promethus_push_to("finish")
    # except:
    #     pass

def fetch_logs(channel_log="training_logs"):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    client, sub = setup_client(channel_log)

    async def run():
        await client.connect()
        await sub.subscribe()
        history = await sub.history(limit=-1)
        logs = []
        for pub in history.publications:
            log_message = pub.data.get('log')
            if log_message:
                logs.append(log_message)
        await client.disconnect()
        return logs

    return loop.run_until_complete(run())

HOST_NAME = os.environ.get('HOST_NAME',"http://127.0.0.1:8080")

def download_checkpoint(weight_zip_path, project_id, checkpoint_id, token):
    url = f"{HOST_NAME}/api/checkpoint_model_marketplace/download/{checkpoint_id}?project_id={project_id}"
    payload = {}
    headers = {
        'accept': 'application/json',
        # 'Authorization': 'Token 5d3604c4c57def9a192950ef7b90d7f1e0bb05c1'
        'Authorization': f'Token {token}'
    }
    response = requests.request("GET", url, headers=headers, data=payload) 
    checkpoint_name = response.headers.get('X-Checkpoint-Name')

    if response.status_code == 200:
        with open(weight_zip_path, 'wb') as f:
            f.write(response.content)
        return checkpoint_name
    
    else: 
        return None

def download_dataset(data_zip_dir, project_id, dataset_id, token):
    # data_zip_path = os.path.join(data_zip_dir, "data.zip")
    url = f"{HOST_NAME}/api/dataset_model_marketplace/download/{dataset_id}?project_id={project_id}"
    payload = {}
    headers = {
        'accept': 'application/json',
        'Authorization': f'Token {token}'
    }

    response = requests.request("GET", url, headers=headers, data=payload)
    dataset_name = response.headers.get('X-Dataset-Name')
    if response.status_code == 200:
        with open(data_zip_dir, 'wb') as f:
            f.write(response.content)
        return dataset_name
    else:
        return None

def upload_checkpoint(checkpoint_model_dir, project_id, token):
    url = f"{HOST_NAME}/api/checkpoint_model_marketplace/upload/"

    payload = {
        "type_checkpoint": "ml_checkpoint",
        "project_id": f'{project_id}',
        "is_training": True
    }
    headers = {
        'accept': 'application/json',
        'Authorization': f'Token {token}'
    }

    checkpoint_name = None

    # response = requests.request("POST", url, headers=headers, data=payload) 
    with open(checkpoint_model_dir, 'rb') as file:
        files = {'file': file}
        response = requests.post(url, headers=headers, files=files, data=payload)
        checkpoint_name = response.headers.get('X-Checkpoint-Name')

    print("upload done")
    return checkpoint_name

def publish_message(channel, data, prefix=True, **kwargs):
    CENTRIFUGE_TOPIC_PREFIX = os.environ.get("CENTRIFUGE_TOPIC_PREFIX", "")
    CENTRIFUGE_API = os.environ.get("CENTRIFUGE_API", "https://rt.aixblock.io/centrifugo/api")
    CENTRIFUGE_API_KEY = os.environ.get("CENTRIFUGE_API_KEY", "ee5f81f5-0f68-48c7-a8e3-d790d92e0fd4")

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

def read_dataset(file_path):
    # Kiểm tra xem thư mục /content/ có tồn tại không
    if os.path.isdir(file_path):
        files = os.listdir(file_path)
        # Kiểm tra xem có file json nào không
        for file in files:
            if file.endswith(".json"):
            # Đọc file json
                with open(os.path.join(file_path, file), "r") as f:
                    data = json.load(f)

                return data
    return None

def is_correct_format(data_json):
    try:
        for item in data_json:
            if not all(key in item for key in ['instruction', 'input', 'output']):
                return False
        return True
    except Exception as e:
        return False
    
def conver_to_hf_dataset(data_json):
    formatted_data = []
    for item in data_json:
        for annotation in item['annotations']:
            question = None
            answer = None
            for result in annotation['result']:
                if result['from_name'] == 'question':
                    question = result['value']['text'][0]
                elif result['from_name'] == 'answer':
                    answer = result['value']['text'][0]
            if question and answer:
                formatted_data.append({
                    'instruction': item['data']['text'],
                    'input': question,
                    'output': answer
                })
    return formatted_data

# class NewModel(LabelStudioMLBase):
class MyModel(AIxBlockMLBase):
    """Custom ML Backend model
    """

    def split_frames(self, video_path, temp_dir, start_frame=0, end_frame=100):
        # Open the video file
        logger.debug(f'Opening video file: {video_path}')
        video = cv2.VideoCapture(video_path)

        # check if loaded correctly
        if not video.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")
        else:
            # display number of frames
            logger.debug(f'Number of frames: {int(video.get(cv2.CAP_PROP_FRAME_COUNT))}')

        frame_count = 0
        while True:
            # Read a frame from the video
            success, frame = video.read()
            if frame_count < start_frame:
                continue
            if frame_count + start_frame >= end_frame:
                break

            # If frame is read correctly, success is True
            if not success:
                logger.error(f'Failed to read frame {frame_count}')
                break

            # Generate a filename for the frame using the pattern with frame number: '%05d.jpg'
            frame_filename = os.path.join(temp_dir, f'{frame_count:05d}.jpg')
            if os.path.exists(frame_filename):
                logger.debug(f'Frame {frame_count}: {frame_filename} already exists')
                yield frame_filename, frame
            else:
                # Save the frame as an image file
                cv2.imwrite(frame_filename, frame)
                logger.debug(f'Frame {frame_count}: {frame_filename}')
                yield frame_filename, frame

            frame_count += 1

        # Release the video object
        video.release()

    def get_prompts(self, context) -> List[Dict]:
        logger.debug(f'Extracting keypoints from context: {context}')
        prompts = []
        for ctx in context['result']:
            # Process each video tracking object separately
            obj_id = ctx['id']
            for obj in ctx['value']['sequence']:
                x = obj['x'] / 100
                y = obj['y'] / 100
                box_width = obj['width'] / 100
                box_height = obj['height'] / 100
                frame_idx = obj['frame'] - 1

                # SAM2 video works with keypoints - convert the rectangle to the set of keypoints within the rectangle

                # bbox (x, y) is top-left corner
                kps = [
                    # center of the bbox
                    [x + box_width / 2, y + box_height / 2],
                    # half of the bbox width to the left
                    [x + box_width / 4, y + box_height / 2],
                    # half of the bbox width to the right
                    [x + 3 * box_width / 4, y + box_height / 2],
                    # half of the bbox height to the top
                    [x + box_width / 2, y + box_height / 4],
                    # half of the bbox height to the bottom
                    [x + box_width / 2, y + 3 * box_height / 4]
                ]

                points = np.array(kps, dtype=np.float32)
                labels = np.array([1] * len(kps), dtype=np.int32)
                prompts.append({
                    'points': points,
                    'labels': labels,
                    'frame_idx': frame_idx,
                    'obj_id': obj_id
                })

        return prompts

    def _get_fps(self, context):
        # get the fps from the context
        frames_count = context['result'][0]['value']['framesCount']
        duration = context['result'][0]['value']['duration']
        return frames_count, duration

    # def convert_mask_to_bbox(self, mask):
    #     # convert mask to bbox
    #     h, w = mask.shape[-2:]
    #     mask_int = mask.reshape(h, w, 1).astype(np.uint8)
    #     contours, _ = cv2.findContours(mask_int, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    #     if len(contours) == 0:
    #         return None
    #     x, y, w, h = cv2.boundingRect(contours[0])
    #     return {
    #         'x': x,
    #         'y': y,
    #         'width': w,
    #         'height': h
    #     }

    def convert_mask_to_bbox(self, mask):
        # squeeze
        mask = mask.squeeze()

        y_indices, x_indices = np.where(mask == 1)
        if len(x_indices) == 0 or len(y_indices) == 0:
            return None

        # Find the min and max indices
        xmin, xmax = np.min(x_indices), np.max(x_indices)
        ymin, ymax = np.min(y_indices), np.max(y_indices)

        # Get mask dimensions
        height, width = mask.shape

        # Calculate bounding box dimensions
        box_width = xmax - xmin + 1
        box_height = ymax - ymin + 1

        # Normalize and scale to percentage
        x_pct = (xmin / width) * 100
        y_pct = (ymin / height) * 100
        width_pct = (box_width / width) * 100
        height_pct = (box_height / height) * 100

        return {
            "x": round(x_pct, 2),
            "y": round(y_pct, 2),
            "width": round(width_pct, 2),
            "height": round(height_pct, 2)
        }


    def dump_image_with_mask(self, frame, mask, output_file, obj_id=None, random_color=False):
        from matplotlib import pyplot as plt
        if random_color:
            color = np.concatenate([np.random.random(3), np.array([0.6])], axis=0)
        else:
            cmap = plt.get_cmap("tab10")
            cmap_idx = 0 if obj_id is None else obj_id
            color = np.array([*cmap(cmap_idx)[:3], 0.6])
        h, w = mask.shape[-2:]
        mask_image = mask.reshape(h, w, 1) * color.reshape(1, 1, -1)

        # create an image file to display image overlayed with mask
        mask_image = (mask_image * 255).astype(np.uint8)
        mask_image = cv2.cvtColor(mask_image, cv2.COLOR_BGRA2BGR)
        mask_image = cv2.addWeighted(frame, 1.0, mask_image, 0.8, 0)
        logger.debug(f'Shapes: frame={frame.shape}, mask={mask.shape}, mask_image={mask_image.shape}')
        # save in file
        logger.debug(f'Saving image with mask to {output_file}')
        cv2.imwrite(output_file, mask_image)


    # def predict(self, tasks: List[Dict], context: Optional[Dict] = None, **kwargs):
    #     """ Returns the predicted mask for a smart keypoint that has been placed."""

    #     from_name, to_name, value = self.get_first_tag_occurence('VideoRectangle', 'Video')

    #     task = tasks[0]
    #     task_id = task['id']
    #     # Get the video URL from the task
    #     video_url = task['data'][value]

    #     # cache the video locally
    #     video_path = get_local_path(video_url, task_id=task_id)
    #     logger.debug(f'Video path: {video_path}')

    #     # get prompts from context
        # prompts = self.get_prompts(context)
        # all_obj_ids = set(p['obj_id'] for p in prompts)
        # # create a map from obj_id to integer
        # obj_ids = {obj_id: i for i, obj_id in enumerate(all_obj_ids)}
        # # find the last frame index
        # first_frame_idx = min(p['frame_idx'] for p in prompts) if prompts else 0
        # last_frame_idx = max(p['frame_idx'] for p in prompts) if prompts else 0
        # frames_count, duration = self._get_fps(context)
        # fps = frames_count / duration

    #     logger.debug(
    #         f'Number of prompts: {len(prompts)}, '
    #         f'first frame index: {first_frame_idx}, '
    #         f'last frame index: {last_frame_idx}, '
    #         f'obj_ids: {obj_ids}')

    #     frames_to_track = MAX_FRAMES_TO_TRACK

    #     # Split the video into frames
        # with tempfile.TemporaryDirectory() as temp_dir:

        #     # # use persisted dir for debug
        #     # temp_dir = '/tmp/frames'
        #     # os.makedirs(temp_dir, exist_ok=True)

        #     # get all frames
        #     frames = list(self.split_frames(
        #         video_path, temp_dir,
        #         start_frame=first_frame_idx,
        #         end_frame=last_frame_idx + frames_to_track + 1
        #     ))
        #     height, width, _ = frames[0][1].shape
        #     logger.debug(f'Video width={width}, height={height}')

        #     # get inference state
        #     inference_state = get_inference_state(temp_dir)
        #     predictor.reset_state(inference_state)

        #     for prompt in prompts:
        #         # multiply points by the frame size
        #         prompt['points'][:, 0] *= width
        #         prompt['points'][:, 1] *= height

        #         _, out_obj_ids, out_mask_logits = predictor.add_new_points(
        #             inference_state=inference_state,
        #             frame_idx=prompt['frame_idx'],
        #             obj_id=obj_ids[prompt['obj_id']],
        #             points=prompt['points'],
        #             labels=prompt['labels']
        #         )

    #         sequence = []

    #         debug_dir = './debug-frames'
    #         os.makedirs(debug_dir, exist_ok=True)

    #         logger.info(f'Propagating in video from frame {last_frame_idx} to {last_frame_idx + frames_to_track}')
    #         for out_frame_idx, out_obj_ids, out_mask_logits in predictor.propagate_in_video(
    #             inference_state=inference_state,
    #             start_frame_idx=last_frame_idx,
    #             max_frame_num_to_track=frames_to_track
    #         ):
    #             real_frame_idx = out_frame_idx + first_frame_idx
    #             for i, out_obj_id in enumerate(out_obj_ids):
    #                 mask = (out_mask_logits[i] > 0.0).cpu().numpy()

    #                 # to debug, save the mask as an image
    #                 # self.dump_image_with_mask(frames[out_frame_idx][1], mask, f'{debug_dir}/{out_frame_idx:05d}_{out_obj_id}.jpg', obj_id=out_obj_id, random_color=True)

    #                 bbox = self.convert_mask_to_bbox(mask)
    #                 if bbox:
    #                     sequence.append({
    #                         'frame': real_frame_idx + 1,
    #                         # 'x': bbox['x'] / width * 100,
    #                         # 'y': bbox['y'] / height * 100,
    #                         # 'width': bbox['width'] / width * 100,
    #                         # 'height': bbox['height'] / height * 100,
    #                         'x': bbox['x'],
    #                         'y': bbox['y'],
    #                         'width': bbox['width'],
    #                         'height': bbox['height'],
    #                         'enabled': True,
    #                         'rotation': 0,
    #                         'time': out_frame_idx / fps
    #                     })

    #         context_result_sequence = context['result'][0]['value']['sequence']

    #         prediction = PredictionValue(
    #             result=[{
    #                 'value': {
    #                     'framesCount': frames_count,
    #                     'duration': duration,
    #                     'sequence': context_result_sequence + sequence,
    #                 },
    #                 'from_name': 'box',
    #                 'to_name': 'video',
    #                 'type': 'videorectangle',
    #                 'origin': 'manual',
    #                 # TODO: current limitation is tracking only one object
    #                 'id': list(all_obj_ids)[0]
    #             }]
    #         )
    #         logger.debug(f'Prediction: {prediction.model_dump()}')

    #         return ModelResponse(predictions=[prediction])

    def action(self, project, command, collection, **kwargs):
        
        print(f"""
                project: {project},
                command: {command},
                collection: {collection},
              """)
        if command.lower() == "train":
            try:
                # checkpoint = kwargs.get("checkpoint")
                # aixblock 
                #
                args = ('dummy', )

                clone_dir = os.path.join(os.getcwd())
                epochs = kwargs.get("num_epochs", 10)
                imgsz = kwargs.get("imgsz", 224)
                project_id = kwargs.get("project_id")
                token = kwargs.get("token")
                checkpoint_version = kwargs.get("checkpoint_version")
                checkpoint_id = kwargs.get("checkpoint")
                dataset_version = kwargs.get("dataset_version")
                dataset_id = kwargs.get("dataset")
                channel_log = kwargs.get("channel_log", "training_logs")
                world_size = kwargs.get("world_size", "1")
                rank = kwargs.get("rank", "0")
                master_add = kwargs.get("master_add")
                master_port = kwargs.get("master_port", "12345")
                # entry_file = kwargs.get("entry_file")
                configs = kwargs.get("configs")

                def func_train_model(clone_dir, project_id, imgsz, epochs, token, checkpoint_version, checkpoint_id, dataset_version, dataset_id):
                    os.makedirs(f'{clone_dir}/data_zip', exist_ok=True)

                    weight_path = os.path.join(clone_dir, f"models")
                    dataset_path = "data"
                    datasets_train = "alpaca_dataset"
                    models_train = "stas/tiny-random-llama-2"

                    if checkpoint_version and checkpoint_id:
                        weight_path = os.path.join(clone_dir, f"models/{checkpoint_version}")
                        if not os.path.exists(weight_path):
                            weight_zip_path = os.path.join(clone_dir, "data_zip/weights.zip")
                            checkpoint_name = download_checkpoint(weight_zip_path, project_id, checkpoint_id, token)
                            if checkpoint_name:
                                print(weight_zip_path)
                                with zipfile.ZipFile(weight_zip_path, 'r') as zip_ref:
                                    zip_ref.extractall(weight_path)

                    if dataset_version and dataset_id:
                        dataset_path = os.path.join(clone_dir, f"datasets/{dataset_version}")
                        if not os.path.exists(dataset_path):
                            data_zip_dir = os.path.join(clone_dir, "data_zip/data.zip")
                            dataset_name = download_dataset(data_zip_dir, project_id, dataset_id, token)
                            if dataset_name: 
                                # if not os.path.exists(dataset_path):
                                with zipfile.ZipFile(data_zip_dir, 'r') as zip_ref:
                                    zip_ref.extractall(dataset_path)

                        data_json = read_dataset(dataset_path)
                        if data_json:
                            if is_correct_format(data_json):
                                formatted_data = data_json
                            else:
                                formatted_data = conver_to_hf_dataset(data_json)

                            with open("./llama_recipes/dataset/data_platform.json", 'w') as f:
                                json.dump(formatted_data, f, ensure_ascii=False, indent=4)

                            datasets_train = "data_platform"
                    # files = [os.path.join(weight_path, filename) for filename in os.listdir(weight_path) if os.path.isfile(os.path.join(weight_path, filename))]
                    # train_dir = os.path.join(os.getcwd(),f"yolov9/runs/train")

                    # script_path = os.path.join(os.getcwd(),f"yolov9/train.py")

                    train_dir = os.path.join(os.getcwd(), "models")
                    log_dir = os.path.join(os.getcwd(), "logs")
                    os.makedirs(train_dir, exist_ok=True)
                    os.makedirs(log_dir, exist_ok=True)

                    if dataset_version:
                        log_profile =  os.path.join(log_dir, "dataset_version")
                    else:
                        log_profile =  os.path.join(log_dir, "profiler")

                    # train_dir = os.path.join(os.getcwd(), "models")

                    os.environ["LOGLEVEL"] = "ERROR"
                    # https://github.com/AILab-CVC/YOLO-World/blob/master/docs/finetuning.md
                    
                    command = [
                        "torchrun",
                        "--nproc_per_node", "1", #< count gpu card in compute
                        "--rdzv-backend", "c10d",
                        "--node-rank", f'{rank}',
                        "--nnodes", f'{world_size}',
                        "--rdzv-endpoint", f'{master_add}:{master_port}',
                        "--master-addr", f'{master_add}',
                        "--master-port", f'{master_port}',
                        "YOLO-World/tools/train.py",
                        "--model_name", f'{models_train}',
                        # "--use_peft", 
                        "--num_epochs", f'{epochs}',
                        "--batch_size_training", "2",
                        # "--peft_method", "lora",
                        "--dataset", f'{datasets_train}',
                        "--save_model",
                        "--dist_checkpoint_root_folder", "model_checkpoints",
                        "--dist_checkpoint_folder", "fine-tuned",
                        "--pure_bf16",
                        "--save_metrics",
                        "--output_dir", "/app/models/",
                        "--use_profiler",
                        "--profiler_dir", f'{log_profile}'
                    ]

                    # subprocess.run(command, shell=True)
                    run_train(command, channel_log)

                    checkpoint_model = f'{train_dir}'
                    checkpoint_model_zip = f'{train_dir}.zip'
                    shutil.make_archive(checkpoint_model_zip, 'zip', checkpoint_model)

                    if os.path.exists(checkpoint_model_zip):
                        # print(checkpoint_model)
                        checkpoint_name = upload_checkpoint(checkpoint_model_zip, project_id, token)
                        if checkpoint_name:
                            models_train = "/app/models/"

                train_thread = threading.Thread(target=func_train_model, args=(clone_dir, project_id, imgsz, epochs, token, checkpoint_version, checkpoint_id, dataset_version, dataset_id, ))

                # train_thread.start()

                return {"message": "train completed successfully"}
                # # use cache to retrieve the data from the previous fit() runs
              
                # os.environ['MASTER_ADDR'] = 'localhost'
                # port = 29500 + random.randint(0, 500)
                # os.environ['MASTER_PORT'] = f'{port}'
                # print(f"Using localhost:{port=}")
                
                # torch.multiprocessing.spawn(self.debug_sp(0), nprocs=1, args=args)

                # return {"message": "train completed successfully"}
            except Exception as e:
                return {"message": f"train failed: {e}"}

        elif command.lower() == "tensorboard":
            def run_tensorboard():
                # train_dir = os.path.join(os.getcwd(), "{project_id}")
                # log_dir = os.path.join(os.getcwd(), "logs")
                p = subprocess.Popen(f"tensorboard --logdir ./logs --host 0.0.0.0 --port=6006", stdout=subprocess.PIPE, stderr=None, shell=True)
                out = p.communicate()
                print(out)

            tensorboard_thread = threading.Thread(target=run_tensorboard)
            tensorboard_thread.start()
            return {"message": "tensorboardx started successfully"}
        
        elif command.lower() == "dashboard":
            link = promethus_grafana.generate_link_public("ml_00")
            return {"Share_url": link}
          
        elif command.lower() == "predict":
            model = YOLO("yolo11m.pt").to(device)
            """ Returns the predicted mask for a smart keypoint that has been placed."""
            imagebase64 = kwargs.get("image","")
            prompts = kwargs.get("prompt", "")
            model_id = kwargs.get("model_id", "")
            context = kwargs.get("text", "")
            token_length = kwargs.get("token_lenght", "")
            tasks = kwargs.get("task", "")
            voice = kwargs.get("voice", None)
            video_frame = kwargs.get("frame", 0)
            video_total_frame = kwargs.get("video_total_frame", 0)
            channel = kwargs.get("channel", None)
            full_video = kwargs.get("full_video", False)
            confidence_threshold = kwargs.get("confidence_threshold", 0.02)
            iou_threshold = kwargs.get("iou_threshold", 0.02)
            annotations_per_frame = kwargs.get("annotations_per_frame", 10)

            detections_data = []
            lablel_classes = []
            lablel_score=[]
            # image_64 = kwargs.get("image")
            # image_classification = pipeline("image-classification", model=model_id)
            
            # task_id = task['id']
            # Get the video URL from the task
            video_url = kwargs.get("video_url", "video_url")

            def download_video(video_url, save_path):
                # Tạo request để tải video từ URL
                response = requests.get(video_url, stream=True)
                
                # Kiểm tra nếu request thành công
                if response.status_code == 200:
                    with open(save_path, 'wb') as video_file:
                        for chunk in response.iter_content(chunk_size=1024):
                            if chunk:
                                video_file.write(chunk)
                    print(f"Video has been downloaded and saved to {save_path}")
                    return save_path  # Trả về đường dẫn đến video đã tải về
                else:
                    print(f"Failed to download video. Status code: {response.status_code}")
                    return None

            # Thay video_url bằng URL video thật của bạn
            local_path = "video.mp4"
            video_path = download_video(video_url, local_path)
            # prompts = None
            
            # try:
            #     if context:
            #         prompts = self.get_prompts(context)
            #         all_obj_ids = set(p['obj_id'] for p in prompts)
            #         # create a map from obj_id to integer
            #         obj_ids = {obj_id: i for i, obj_id in enumerate(all_obj_ids)}
            #         # find the last frame index
            #         first_frame_idx = min(p['frame_idx'] for p in prompts) if prompts else 0
            #         last_frame_idx = max(p['frame_idx'] for p in prompts) if prompts else 0
            #         frames_count, duration = self._get_fps(context)
            #         fps = frames_count / duration
            #     else:
            #         # prompts = None
            #         cap = cv2.VideoCapture(video_path)
            #         # Lấy FPS từ video
            #         fps = cap.get(cv2.CAP_PROP_FPS) 
            # except:
            #     # prompts = None
            #     cap = cv2.VideoCapture(video_path)
            #     # Lấy FPS từ video
            #     fps = cap.get(cv2.CAP_PROP_FPS)

            _frames_generator=[]
            # Split the video into frames
            with tempfile.TemporaryDirectory() as temp_dir:
                video_frames_directory_path = os.path.join(temp_dir, "video_frames")
                import supervision as sv

                video_info = sv.VideoInfo.from_video_path(video_path)

                frames_generator = sv.get_video_frames_generator( source_path=video_path)
               
                # for i, frame in enumerate(frames_generator):
                #     # if i >= video_frame and i <= video_frame+_video_info.fps:
                #     if i == video_frame:
                #         _frames_generator.append(frame)
                        
                # # Tạo đối tượng ImageSink để lưu khung hình
                # sink = sv.ImageSink(
                #     target_dir_path=video_frames_directory_path,
                #     image_name_pattern="{:05d}.jpeg"
                # )

                # # Lưu từng khung hình vào thư mục
                # with sink:
                #     for frame in _frames_generator:
                #         sink.save_image(frame)

                lablel_classes.append("low performance gpu")

                # Tạo video đầu ra
                output_video_path = os.path.join("output_video.mp4")
                
                # frames_paths = sorted(sv.list_files_with_extensions(
                #     directory=video_frames_directory_path,
                #     extensions=["jpeg"]
                # ))

                # colors = ['#FF1493', '#00BFFF', '#FF6347', '#FFD700']
                results = []
                # confidence_threshold = 0.02
                # iou_threshold= 0.02
                with_segmentation = False
                with_confidence = False
                with_class_agnostic_nms = True

                prompts = kwargs.get("prompt", "")
                categories=['human','car','dog','cat','person','walking']
                
                if prompts and prompts != "":
                    categories = prompts.split(",")

                YOLO_WORLD_MODEL.set_classes(categories)
                video_info = sv.VideoInfo.from_video_path(video_path)

                if video_total_frame == 0:
                    frame_count = sum(1 for _ in frames_generator)
                    video_total_frame=frame_count
                    fps = video_info.fps
                else:
                    time = video_info.total_frames / video_info.fps
                    fps = video_total_frame/time
               
                frames_generator = sv.get_video_frames_generator(source_path=video_path, stride=int(video_info.fps/fps))
                _frames_generator=[]
                for i, frame in enumerate(frames_generator):
                    # if i >= video_frame and i <= video_frame+_video_info.fps:
                    if not full_video:
                        if i == video_frame:
                            idx = video_frame + 1
                            _frames_generator.append(frame)
                    else:
                        video_frame = 0
                        idx = 1
                        _frames_generator.append(frame)
                # print(len(_frames_generator))
                with sv.VideoSink(output_video_path, video_info=video_info) as sink:
                    # cap = cv2.VideoCapture(video_path)
                    track_history = defaultdict(lambda: [])
                    for frame in _frames_generator:
                        results_yolo = model.track(frame, persist=True, conf=confidence_threshold, iou=(1 - iou_threshold))
                        if len(results_yolo) == 0:
                            continue
                        boxes = results_yolo[0].boxes.xywh.cpu()

                        if results_yolo[0].boxes: 
                            track_ids = results_yolo[0].boxes.id.int().cpu().tolist()
                            classes = results_yolo[0].boxes.cls.int().cpu().tolist()  # Lấy danh sách ID nhãn
                            # annotated_frame = results_yolo[0].plot()
                            
                            for box, track_id, class_id in zip(boxes, track_ids, classes):
                                x, y, w, h = box
                                track = track_history[track_id]
                                track.append((float(x), float(y)))
                                if len(track) > 30:
                                    track.pop(0)
                                # points = np.hstack(track).astype(np.int32).reshape((-1, 1, 2))
                                # cv2.polylines(annotated_frame, [points], isClosed=False, color=(230, 230, 230), thickness=10)
                                
                                # Lấy tên nhãn dựa trên class_id
                                label_name = results_yolo[0].names[class_id]
                                
                                # Tạo dictionary detection_info để lưu thông tin phát hiện
                                detection_info = {
                                    "enabled": False,          
                                    "frame": idx,
                                    "rotation": 0,             
                                    "time": idx / fps,  
                                    'x': float((x - w/2) / video_info.width )* 100,
                                    'y': float((y - h/2) / video_info.height )* 100,
                                    'width': float(w / video_info.width )* 100,
                                    'height': float(h / video_info.height )* 100,
                                }
                                
                                # Tạo dictionary detection_result để lưu kết quả phát hiện
                                detection_result = next((result for result in results if result["id"] == track_id), None)
        
                                if detection_result:
                                    # Nếu track_id đã tồn tại, thêm detection_info vào sequence
                                    detection_result["value"]["sequence"].append(detection_info)
                                else:
                                    detection_result = {
                                        "from_name": "box",
                                        "id": track_id,
                                        "origin": "manual",
                                        "to_name": "video",
                                        "type": "videorectangle",
                                        "value": {
                                            "duration": video_total_frame / fps,  # Tính toán duration
                                            "framesCount": video_total_frame,  # Tổng số khung hình trong video
                                            "labels": [label_name],  # Gán tên nhãn vào đây
                                            "score": results_yolo[0].boxes.conf[0].item(),
                                            "sequence": [detection_info]
                                        }
                                    }
                                    results.append(detection_result)
                        
                        idx = idx +1
                        # if idx == 10:
                        #     break
                    # for _ in tqdm(range(video_info.total_frames), desc="Processing video..."):
                    #     frame = next(_frames_generator)
                        # _results = YOLO_WORLD_MODEL.infer(frame, confidence=confidence_threshold)
                        # detections = sv.Detections.from_inference(_results)
                        # detections = detections.with_nms(
                        #     class_agnostic=with_class_agnostic_nms,
                        #     threshold=iou_threshold
                        # )
                        # if with_segmentation:
                        #     detections.mask = inference_with_boxes(
                        #         image=frame,
                        #         xyxy=detections.xyxy,
                        #         model=EFFICIENT_SAM_MODEL,
                        #         device=DEVICE)
                            
                        # # print(detections)
                        # score=0
                        # label=[]
                        # if len(detections.confidence) > 0:
                        #     score=detections.confidence[0]
                        # if len( detections.data['class_name']) > 0:
                        #     label.append(detections.data['class_name'][0])
                        # if with_segmentation:
                        #     # Giả sử bạn có thể lấy được label cho từng mask
                        #     for mask_index, mask in enumerate(detections.mask):
                        #         bbox = self.convert_mask_to_bbox(mask)  # Chuyển đổi từng mask thành bbox
                        #         # print(detections.tracker)
                        #         # Tạo đối tượng phát hiện
                        #         detection_info = {
                        #             "enabled": True,
                        #             "frame": (video_frame)+mask_index + 1,  # Frame hiện tại
                        #             "height": bbox['height'],
                        #             "rotation": 0,
                        #             "time": (video_frame)+mask_index / fps,  # Tính toán thời gian
                        #             "width": bbox['width'],
                        #             "x": bbox['x'],
                        #             "y": bbox['y']
                        #         }

                        #         # Tạo kết quả cho đối tượng phát hiện
                        #         detection_result = {
                        #             "from_name": "box",
                        #             "id": str(uuid4()),  # Tạo ID duy nhất cho detection
                        #             "origin": "manual",
                        #             "to_name": "video",
                        #             "type": "videorectangle",
                        #             "value": {
                        #                 "duration": video_total_frame / fps,  # Tính toán duration
                        #                 "framesCount": video_total_frame,  # Tổng số khung hình trong video
                        #                 "labels": label,  # Thay thế bằng label thực tế nếu cần
                        #                 "score": score,
                        #                 "sequence": [detection_info]  # Thêm thông tin phát hiện vào chuỗi
                        #             }
                        #         }

                        #         # print(results)
                        #         # Kiểm tra xem đối tượng đã được thêm vào danh sách kết quả chưa
                                
                        #         existing_result = next((res for res in results if res["value"]["labels"] == detection_result["value"]["labels"]), None)
                                
                        #         if existing_result:
                        #         #     # Nếu đã tồn tại, thêm thông tin phát hiện vào chuỗi của kết quả đó
                        #             existing_result["value"]["sequence"].append(detection_info)
                        #         else:
                        #             # Nếu chưa tồn tại, thêm kết quả mới vào danh sách kết quả
                        #             results.append(detection_result)
                        #             print(results)
                        # else:
                        #     #=====  obj tracking ==================
                        #     tracker = sv.ByteTrack()
                        #     detections_tracking = tracker.update_with_detections(detections) 
                        #     bounding_box_annotator = sv.BoundingBoxAnnotator()
                        #     label_annotator = sv.LabelAnnotator()
                        #     labels = [f"#{tracker_id}" for tracker_id in detections_tracking.tracker_id]
                        #     annotated_frame = bounding_box_annotator.annotate(
                        #         scene=frame.copy(), detections=detections_tracking)
                        #     annotated_frame = label_annotator.annotate(
                        #         scene=annotated_frame, detections=detections_tracking, labels=labels)
                            
                        #     # print(detections_tracking)
                        #     #=====  obj tracking ==================
                        #     for xyxy_index, xyxy in enumerate(detections.xyxy):
                        #         # print(detections)
                        #         # print(xyxy[2]-xyxy[0])
                        #         # print(xyxy[3]-xyxy[1])
                               
                        #         # Tạo đối tượng phát hiện
                        #         detection_info = {
                        #             "enabled": False,
                        #             "frame": (video_frame)+idx, #+ 1,  # Frame hiện tại
                        #             # "height": xyxy[3]-xyxy[1],
                        #             "rotation": 0,
                        #             "time": (video_frame)+idx / fps,  # Tính toán thời gian
                        #             # "width": xyxy[2]-xyxy[0],
                        #             # "x": bbox[0],
                        #             # "y": bbox[1]
                        #             'x': (xyxy[0]/  video_info.width )* 100,
                        #             'y': (xyxy[1] /  video_info.height )* 100,
                        #             'width': (( xyxy[2]-xyxy[0])/  video_info.width) * 100,
                        #             'height': ((xyxy[3]-xyxy[1])/ video_info.height) * 100
                        #         }

                        #         # Tạo kết quả cho đối tượng phát hiện
                        #         detection_result = {
                        #             "from_name": "box",
                        #             "id": str(uuid4()),  # Tạo ID duy nhất cho detection
                        #             "origin": "manual",
                        #             "to_name": "video",
                        #             "type": "videorectangle",
                        #             "value": {
                        #                 "duration": video_total_frame / fps,  # Tính toán duration
                        #                 "framesCount": video_total_frame,  # Tổng số khung hình trong video
                        #                 "labels": label,  # Thay thế bằng label thực tế nếu cần
                        #                 "score": score,
                        #                 "sequence": [detection_info]  # Thêm thông tin phát hiện vào chuỗi
                        #             }
                        #         }

                        #         # print(results)
                        #         # Kiểm tra xem đối tượng đã được thêm vào danh sách kết quả chưa
                                
                        #         # existing_result = next((res for res in results if res["value"]["labels"] == detection_result["value"]["labels"]), None)
                                
                        #         # if existing_result:
                        #         # #     # Nếu đã tồn tại, thêm thông tin phát hiện vào chuỗi của kết quả đó
                        #         #     existing_result["value"]["sequence"].append(detection_info)
                        #         # else:
                        #         #     # Nếu chưa tồn tại, thêm kết quả mới vào danh sách kết quả
                        #         results.append(detection_result)
                        #         # print(results)

                            # idx = idx +1
                            # if idx == 10:
                            #     break

                        # if full_annotation:
                        #     publish_message(
                        #         channel=f'{channel}', 
                        #         data={"type": "Danger", "message": f'{[detection_result]}'},
                        #         prefix=False
                        #     )
                # for result in results:
                #     if result["value"]["sequence"]:
                #         last_detection_info = result["value"]["sequence"][-1].copy()  # Sao chép phần tử cuối cùng
                #         last_detection_info["enabled"] = False  # Đặt enabled = False
                #         last_detection_info["time"] += 1/fps
                #         result["value"]["sequence"].append(last_detection_info)
                # if os.path.exists(video_path):
                #     os.remove(video_path)
                
                # if os.path.exists(output_video_path):
                #     os.remove(output_video_path)

                return {"message": "predict completed successfully", "result": results}
                      
            # except Exception as e:
            #     print(e)
            #     return {"message": "predict failed", "result": None}
            
        elif command.lower() == "logs":
            channel_log = kwargs.get("channel_log", "training_logs")
            logs = fetch_logs(channel_log)
            return {"message": "command not supported", "result": logs}
        
        elif command.lower() == "stop":
            subprocess.run(["pkill", "-9", "-f", "llama_recipes/finetuning.py"])
            return {"message": "command not supported", "result": "Done"}
        
        else:
            return {"message": "command not supported", "result": None}
            
            
            # return {"message": "train completed successfully"}
        
    def model(self, project, **kwargs):
        print(kwargs)
        task = kwargs.get("task", None)
        
        import gradio as gr
        if task:
            TYPE_ENV = task

        # css = """
        # .feedback .tab-nav {
        #     justify-content: center;
        # }

        # .feedback button.selected{
        #     background-color:rgb(115,0,254); !important;
        #     color: #ffff !important;
        # }

        # .feedback button{
        #     font-size: 16px !important;
        #     color: black !important;
        #     border-radius: 12px !important;
        #     display: block !important;
        #     margin-right: 17px !important;
        #     border: 1px solid var(--border-color-primary);
        # }

        # .feedback div {
        #     border: none !important;
        #     justify-content: center;
        #     margin-bottom: 5px;
        # }

        # .feedback .panel{
        #     background: none !important;
        # }


        # .feedback .unpadded_box{
        #     border-style: groove !important;
        #     width: 500px;
        #     height: 345px;
        #     margin: auto;
        # }

        # .feedback .secondary{
        #     background: rgb(225,0,170);
        #     color: #ffff !important;
        # }

        # .feedback .primary{
        #     background: rgb(115,0,254);
        #     color: #ffff !important;
        # }

        # .upload_image button{
        #     border: 1px var(--border-color-primary) !important;
        # }
        # .upload_image {
        #     align-items: center !important;
        #     justify-content: center !important;
        #     border-style: dashed !important;
        #     width: 500px;
        #     height: 345px;
        #     padding: 10px 10px 10px 10px
        # }
        # .upload_image .wrap{
        #     align-items: center !important;
        #     justify-content: center !important;
        #     border-style: dashed !important;
        #     width: 500px;
        #     height: 345px;
        #     padding: 10px 10px 10px 10px
        # }

        # .webcam_style .wrap{
        #     border: none !important;
        #     align-items: center !important;
        #     justify-content: center !important;
        #     height: 345px;
        # }

        # .webcam_style .feedback button{
        #     border: none !important;
        #     height: 345px;
        # }

        # .webcam_style .unpadded_box {
        #     all: unset !important;
        # }

        # .btn-custom {
        #     background: rgb(0,0,0) !important;
        #     color: #ffff !important;
        #     width: 200px;
        # }

        # .title1 {
        #     margin-right: 90px !important;
        # }

        # .title1 block{
        #     margin-right: 90px !important;
        # }

        # """

        with gr.Blocks(css=css) as demo2:
            with gr.Row():
                with gr.Column(scale=10):
                    gr.Markdown(
                        """
                        # Theme preview: `AIxBlock`
                        """
                    )

            import numpy as np
            def numpy_to_base64(np_array, format="JPEG"):
                    """
                    Chuyển đổi một mảng NumPy (hình ảnh) sang chuỗi base64.
                    
                    Parameters:
                    - np_array: Mảng NumPy chứa dữ liệu hình ảnh.
                    - format: Định dạng tệp hình ảnh (ví dụ: JPEG, PNG).
                    
                    Returns:
                    - Chuỗi base64 đại diện cho hình ảnh.
                    """
                    # Chuyển đổi mảng NumPy thành đối tượng hình ảnh PIL
                    image = Image.fromarray(np_array.astype("uint8"))
                    
                    # Lưu hình ảnh vào một buffer bằng BytesIO
                    buffered = BytesIO()
                    image.save(buffered, format=format)
                    
                    # Mã hóa nội dung buffer thành base64
                    img_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
                    
                    return img_base64
            
            def predict(input_img):
                import cv2
                print(input_img)
                img_64 = numpy_to_base64(input_img)
                result = self.action(project, "predict", "", data={"image": img_64})
                print(result)
                if result['result']:
                    if TYPE_ENV == "DETECTION" or TYPE_ENV == 'polygon-segmentation':
                        for res in result['result']:  # Lặp qua từng phần tử trong danh sách kết quả
                    # points = res['value']['points']  # Tọa độ box [x_left, y_top, x_right, y_bottom]
                            original_width = res['original_width']
                            original_height = res['original_height']
                            label = res['value']['rectanglelabels'][0]  # Tên nhãn (label)
                            score = res['score']  # Điểm tin cậy (confidence score)

                            x_left_pct = res['value']['x']
                            y_top_pct = res['value']['y']
                            width_pct = res['value']['width']
                            height_pct = res['value']['height']

                            # Tính toán lại tọa độ và kích thước bounding box trong ảnh gốc
                            x_left = (x_left_pct / 100) * original_width
                            y_top = (y_top_pct / 100) * original_height
                            width = (width_pct / 100) * original_width
                            height = (height_pct / 100) * original_height

                            # Chuyển đổi tọa độ thành kiểu int nếu cần
                            x_left, y_top, x_right, y_bottom = int(x_left), int(y_top), int(x_left + width), int(y_top + height)

                            # Vẽ hình chữ nhật lên ảnh
                            input_img = cv2.rectangle(input_img, (x_left, y_top), (x_right, y_bottom), color=(255, 0, 0), thickness=2)

                            # Vẽ tên nhãn lên ảnh
                            input_img = cv2.putText(input_img, label, (x_left, y_top), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                            score_text = f"Score: {score:.2f}"
                            input_img = cv2.putText(input_img, score_text, (x_left, y_top + 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

                            
                    elif TYPE_ENV == "SEGMENT" or TYPE_ENV == 'bounding-boxes-segmentation':
                        for res in result['result']:
                            original_width = res['original_width']
                            original_height = res['original_height']
                            points = np.array(res['value']['points'], np.int32)  # Chuyển các điểm về dạng numpy array
                            points = points * [original_width / 100, original_height / 100]
                            label = res['value']['polygonlabels'][0] 

                            score = res['score']  
                            points = points.astype(np.int32)

                            input_img = cv2.fillPoly(input_img, [points], color=(0, 255, 0))
                            input_img = cv2.polylines(input_img, [points], isClosed=True, color=(0, 255, 0), thickness=2)

                            input_img = cv2.putText(input_img, label, (points[0][0], points[0][1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                            score_text = f"Score: {score:.2f}"
                            input_img = cv2.putText(input_img, score_text, (points[0][0], points[0][1] + 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

                return input_img

            def get_checkpoint_list(project):
                print("GETTING CHECKPOINT LIST")
                print(f"Proejct: {project}")
                import os
                checkpoint_list = [i for i in os.listdir("yolov8/models") if i.endswith(".pt")]
                checkpoint_list = [f"<a href='./yolov8/checkpoints/{i}' download>{i}</a>" for i in
                                   checkpoint_list]
                if os.path.exists(f"yolov8/{project}"):
                    for folder in os.listdir(f"yolov8/{project}"):
                        if "train" in folder:
                            project_checkpoint_list = [i for i in
                                                       os.listdir(f"yolov8/{project}/{folder}/weights") if
                                                       i.endswith(".pt")]
                            project_checkpoint_list = [
                                f"<a href='./yolov8/{project}/{folder}/weights/{i}' download>{folder}-{i}</a>"
                                for i in project_checkpoint_list]
                            checkpoint_list.extend(project_checkpoint_list)

                return "<br>".join(checkpoint_list)

            def process_video(video_path):
                # Mở video tải lên từ đường dẫn
                cap = cv2.VideoCapture(video_path)

                # Kiểm tra nếu video được mở thành công
                if not cap.isOpened():
                    return "Error: Could not open video"

                # Lấy thông tin về video
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

                # Tạo đối tượng để ghi video đầu ra
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                out = cv2.VideoWriter('processed_video.mp4', fourcc, fps, (frame_width, frame_height))

                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break  # Dừng nếu không còn frame nào

                    # Xử lý frame
                    processed_frame = predict(frame)

                    # Viết frame đã xử lý vào video output
                    out.write(processed_frame)

                # Giải phóng các tài nguyên
                cap.release()
                out.release()

                return 'processed_video.mp4'

            def clear():
                """Hàm xóa đầu vào và đầu ra."""
                return None, None
            
            with gr.Tabs(elem_classes=["feedback"]) as parent_tabs:
                # with gr.TabItem("Demo", id=0):
                #     with gr.Tabs() as demo_sub_tabs:
                #             # Tab con cho Upload Image
                #             with gr.TabItem("Upload Image"):
                #                 with gr.Row():
                #                     gr.Markdown("## Input", elem_classes=["title1"])
                #                     gr.Markdown("## Output", elem_classes=["title1"])

                #                 gr.Interface(predict,
                #                                 gr.Image(elem_classes=["upload_image"], sources="upload", container=False, height=345,
                #                                         show_label=False),
                #                                 gr.Image(elem_classes=["upload_image"], container=False, height=345, show_label=False),
                #                                 # allow_flagging=False
                #                                 )

                #             with gr.TabItem("Webcam Capture"):
                #                 with gr.Row():
                #                     gr.Markdown("## Input", elem_classes=["title1"])
                #                     gr.Markdown("## Output", elem_classes=["title1"])

                #                 # Row for Input and Output columns
                #                 with gr.Row():
                #                     # Column for Input (Webcam and Buttons)
                #                     with gr.Column():
                #                         # Webcam stream input
                #                         webcam_feed = gr.Image(
                #                             sources="webcam",
                #                             elem_classes=["upload_image"],
                #                             container=False,
                #                             height=345,
                #                             show_label=False
                #                         )

                #                         # Buttons under the Input column
                #                         with gr.Row():
                #                             clear_button = gr.Button("Clear")
                #                             submit_button = gr.Button("Submit", elem_classes=["primary"])


                #                     # Column for Output
                #                     with gr.Column():
                #                         # Processed Output
                #                         processed_output = gr.Image(
                #                             elem_classes=["upload_image"],
                #                             container=False,
                #                             height=345,
                #                             show_label=False
                #                         )

                #                 # Button functionality
                #                 submit_button.click(
                #                     fn=predict,  # Gọi hàm xử lý
                #                     inputs=webcam_feed,  # Đầu vào là webcam
                #                     outputs=processed_output  # Hiển thị kết quả
                #                 )

                #                 clear_button.click(
                #                     fn=clear,  # Gọi hàm xóa
                #                     inputs=None,  # Không cần đầu vào
                #                     outputs=[webcam_feed, processed_output]  # Xóa cả webcam feed và kết quả
                #                 )

                with gr.TabItem("Video", id=0):
                    # gr.Image(elem_classes=["upload_image"], sources="clipboard", height=345, container=False,
                    #           show_label=False)
                    with gr.Tabs() as demo_sub_tabs:
                        with gr.TabItem("Live cam"):
                            with gr.Column(elem_classes=["my-column"]):
                                with gr.Group(elem_classes=["my-group"]):
                                    image = WebRTC(label="Stream", rtc_configuration=rtc_configuration)

                                image.stream(
                                    fn=predict, inputs=[image], outputs=[image], time_limit=10
                                )
                        with gr.TabItem("Upload Video"):
                            with gr.Row():
                                gr.Markdown("## Input", elem_classes=["title1"])
                                gr.Markdown("## Output", elem_classes=["title1"])

                            with gr.Row():
                                # Cột đầu tiên cho video input
                                with gr.Column():
                                    video_input = gr.Video(label="Upload Video", format="mp4")
                                    submit_button = gr.Button("Process Video")

                                # Cột thứ hai cho video output và nút submit
                                with gr.Column():
                                    video_output = gr.Video(label="Processed Video")
                                
                                submit_button.click(
                                        fn=process_video, inputs=[video_input], outputs=[video_output]
                                    )


        gradio_app, local_url, share_url = demo2.launch(share=True, quiet=True, prevent_thread_lock=True, server_name='0.0.0.0',show_error=True)

        return {"share_url": share_url, 'local_url': local_url}
    
    def model_trial(self, project, **kwargs):
        import gradio as gr 


        css = """
        .feedback .tab-nav {
            justify-content: center;
        }

        .feedback button.selected{
            background-color:rgb(115,0,254); !important;
            color: #ffff !important;
        }

        .feedback button{
            font-size: 16px !important;
            color: black !important;
            border-radius: 12px !important;
            display: block !important;
            margin-right: 17px !important;
            border: 1px solid var(--border-color-primary);
        }

        .feedback div {
            border: none !important;
            justify-content: center;
            margin-bottom: 5px;
        }

        .feedback .panel{
            background: none !important;
        }


        .feedback .unpadded_box{
            border-style: groove !important;
            width: 500px;
            height: 345px;
            margin: auto;
        }

        .feedback .secondary{
            background: rgb(225,0,170);
            color: #ffff !important;
        }

        .feedback .primary{
            background: rgb(115,0,254);
            color: #ffff !important;
        }

        .upload_image button{
            border: 1px var(--border-color-primary) !important;
        }
        .upload_image {
            align-items: center !important;
            justify-content: center !important;
            border-style: dashed !important;
            width: 500px;
            height: 345px;
            padding: 10px 10px 10px 10px
        }
        .upload_image .wrap{
            align-items: center !important;
            justify-content: center !important;
            border-style: dashed !important;
            width: 500px;
            height: 345px;
            padding: 10px 10px 10px 10px
        }

        .webcam_style .wrap{
            border: none !important;
            align-items: center !important;
            justify-content: center !important;
            height: 345px;
        }

        .webcam_style .feedback button{
            border: none !important;
            height: 345px;
        }

        .webcam_style .unpadded_box {
            all: unset !important;
        }

        .btn-custom {
            background: rgb(0,0,0) !important;
            color: #ffff !important;
            width: 200px;
        }

        .title1 {
            margin-right: 90px !important;
        }

        .title1 block{
            margin-right: 90px !important;
        }

        """

        with gr.Blocks(css=css) as demo:
            with gr.Row():
                with gr.Column(scale=10):
                    gr.Markdown(
                        """
                        # Theme preview: `AIxBlock`
                        """
                    )

            import numpy as np
            def predict(input_img):
            
                # result = self.action(project, "predict",collection="",data={"img":input_img})
                # print(result)
                # if result['result']:
                #     boxes = result['result']['boxes']
                #     names = result['result']['names']
                #     labels = result['result']['labels']
                    
                #     for box, label in zip(boxes, labels):
                #         box = [int(i) for i in box]
                #         label = int(label)
                #         input_img = cv2.rectangle(input_img, box, color=(255, 0, 0), thickness=2)
                #         # input_img = cv2.(input_img, names[label], (box[0], box[1]), color=(255, 0, 0), size=1)
                #         input_img = cv2.putText(input_img, names[label], (box[0], box[1]), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                        
                return input_img
            
            def download_btn(evt: gr.SelectData):
                print(f"Downloading {dataset_choosen}")
                return f'<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css"><a href="/my_ml_backend/datasets/{evt.value}" style="font-size:50px"> <i class="fa fa-download"></i> Download this dataset</a>'
                
            def trial_training(dataset_choosen):
                print(f"Training with {dataset_choosen}")
                result = self.action(project, "train",collection="",data=dataset_choosen)
                return result['message']

            def get_checkpoint_list(project):
                print("GETTING CHECKPOINT LIST")
                print(f"Proejct: {project}")
                import os
                checkpoint_list = [i for i in os.listdir("my_ml_backend/models") if i.endswith(".pt")]
                checkpoint_list = [f"<a href='./my_ml_backend/checkpoints/{i}' download>{i}</a>" for i in checkpoint_list]
                if os.path.exists(f"my_ml_backend/{project}"):
                    for folder in os.listdir(f"my_ml_backend/{project}"):
                        if "train" in folder:
                            project_checkpoint_list = [i for i in os.listdir(f"my_ml_backend/{project}/{folder}/weights") if i.endswith(".pt")]
                            project_checkpoint_list = [f"<a href='./my_ml_backend/{project}/{folder}/weights/{i}' download>{folder}-{i}</a>" for i in project_checkpoint_list]
                            checkpoint_list.extend(project_checkpoint_list)
                
                return "<br>".join(checkpoint_list)

            def tab_changed(tab):
                if tab == "Download":
                    get_checkpoint_list(project=project)
            
            def upload_file(file):
                return "File uploaded!"
            
            with gr.Tabs(elem_classes=["feedback"]) as parent_tabs:
                with gr.TabItem("Image", id=0):   
                    with gr.Row():
                        gr.Markdown("## Input", elem_classes=["title1"])
                        gr.Markdown("## Output", elem_classes=["title1"])
                    
                    gr.Interface(predict, gr.Image(elem_classes=["upload_image"], sources="upload", container = False, height = 345,show_label = False), 
                                gr.Image(elem_classes=["upload_image"],container = False, height = 345,show_label = False), allow_flagging = False             
                    )


                # with gr.TabItem("Webcam", id=1):    
                #     gr.Image(elem_classes=["webcam_style"], sources="webcam", container = False, show_label = False, height = 450)

                # with gr.TabItem("Video", id=2):    
                #     gr.Image(elem_classes=["upload_image"], sources="clipboard", height = 345,container = False, show_label = False)

                # with gr.TabItem("About", id=3):  
                #     gr.Label("About Page")

                with gr.TabItem("Trial Train", id=2):
                    gr.Markdown("# Trial Train")
                    with gr.Column():
                        with gr.Column():
                            gr.Markdown("## Dataset template to prepare your own and initiate training")
                            with gr.Row():
                                #get all filename in datasets folder
                                datasets = [(f"dataset{i}", name) for i, name in enumerate(os.listdir('./my_ml_backend/datasets'))]
                                
                                dataset_choosen = gr.Dropdown(datasets, label="Choose dataset", show_label=False, interactive=True, type="value")
                                # gr.Button("Download this dataset", variant="primary").click(download_btn, dataset_choosen, gr.HTML())
                                download_link = gr.HTML("""
                                        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css">
                                        <a href='' style="font-size:24px"><i class="fa fa-download" ></i> Download this dataset</a>""")
                                
                                dataset_choosen.select(download_btn, None, download_link)
                                
                                #when the button is clicked, download the dataset from dropdown
                                # download_btn
                            gr.Markdown("## Upload your sample dataset to have a trial training")
                            # gr.File(file_types=['tar','zip'])
                            gr.Interface(predict, gr.File(elem_classes=["upload_image"],file_types=['tar','zip']), 
                                gr.Label(elem_classes=["upload_image"],container = False), allow_flagging = False             
                    )
                            with gr.Row():
                                gr.Markdown(f"## You can attemp up to {2} FLOps")
                                gr.Button("Trial Train", variant="primary").click(trial_training, dataset_choosen, None)
                
                # with gr.TabItem("Download"):
                #     with gr.Column():
                #         gr.Markdown("## Download")
                #         with gr.Column():
                #             gr.HTML(get_checkpoint_list(project))

        gradio_app, local_url, share_url = demo.launch(share=True, quiet=True, prevent_thread_lock=True, server_name='0.0.0.0',show_error=True)
   
        return {"share_url": share_url, 'local_url': local_url}
    
    def download(self, project, **kwargs):
        return super().download(project, **kwargs)
