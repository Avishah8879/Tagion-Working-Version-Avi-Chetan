# python3.10 -m pip install --upgrade bitsandbytes transformers peft accelerate datasets trl huggingface_hub
# python3.10 -m pip install auto-round
# jupyter notebook --NotebookApp.allow_origin='https://colab.research.google.com' --port=8888 --NotebookApp.port_retries=0
# python3.10 -m pip install --upgrade bitsandbytes transformers peft accelerate datasets trl huggingface_hub
# python3.10 -m pip install auto-round
# jupyter notebook --NotebookApp.allow_origin='https://colab.research.google.com' --port=8888 --NotebookApp.port_retries=0
import torch, os
from datasets import load_dataset
from peft import LoraConfig, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from trl import SFTTrainer
import argparse
import json
from huggingface_hub.hf_api import HfFolder; HfFolder.save_token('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')
import wandb
wandb.login('allow',"69b9681e7dc41d211e8c93a3ba9a6fb8d781404a")
import os
os.environ["CUDA_VISIBLE_DEVICES"] = "0,1"

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

parser = argparse.ArgumentParser(description='AIxBlock')
parser.add_argument('--training_args_json', type=str, default=None, help="JSON string for training arguments")
parser.add_argument('--dataset_local', type=str, default=None, help="dataset id")

# Phân tích các tham số dòng lệnh
args = parser.parse_args()

dataset_local = args.dataset_local
is_use_local = False
# Nếu có file JSON, đọc và phân tích nó
print(args.training_args_json)
if args.training_args_json:
    with open(args.training_args_json, 'r') as f:
        training_args_dict = json.load(f)
else:
    training_args_dict = {}

#use bf16 and FlashAttention if supported
if torch.cuda.is_bf16_supported():
#   os.system('python3.10 -m pip install flash_attn')
  compute_dtype = torch.bfloat16
  attn_implementation = 'flash_attention_2'
else:
  compute_dtype = torch.float16
  attn_implementation = 'sdpa'
torch.set_grad_enabled(True)
model_name = "tonyshark/deepseek-v3-1b"
#Tokenizer
tokenizer = AutoTokenizer.from_pretrained(model_name, add_eos_token=True, use_fast=True, trust_remote_code=True)
# tokenizer.pad_token = tokenizer.eos_token
# tokenizer.pad_token_id =  tokenizer.eos_token_id
# tokenizer.padding_side = 'left'
EOS_TOKEN = tokenizer.eos_token  # Must add EOS_TOKEN
alpaca_prompt = """Below is an instruction that describes a task, paired with an input that provides further context. Write a response that appropriately completes the request.

                ### Instruction:
                {}

                ### Input:
                {}

                ### Response:
                {}"""

def formatting_prompts_func(examples):
    instructions = examples["instruction"]
    inputs       = examples["input"]
    outputs      = examples["output"]
    texts = []
    for instruction, input, output in zip(instructions, inputs, outputs):
        text = alpaca_prompt.format(instruction, input, output) + EOS_TOKEN
        texts.append(text)
    return {"text": texts}

def tokenizer_func(examples):
    instructions = examples["instruction"]
    inputs       = examples["input"]
    outputs      = examples["output"]

    # outputs      = examples["text"]
    # outputs      = examples["input_ids"]
    texts = []
    for instruction, input, output in zip(instructions, inputs, outputs):
        text = alpaca_prompt.format(instruction, input, output) + EOS_TOKEN
        texts.append(text)
    return tokenizer("".join(texts),truncation=True, padding=True, max_length=128, return_tensors="pt")
                # examples follow format of resp json files
 # train_dataset = ds.map(tokenizer_func,remove_columns=ds.column_names, batched=True)
if "dataset_id" in training_args_dict:
    dataset_id= training_args_dict["dataset_id"] #"Sujithanumala/Llama_3.2_1B_IT_dataset"
else:
    dataset_id = "goutampunasiya/pretraining-data-stories-input-ids"

    if dataset_local:
        dataset_id = dataset_local
        is_use_local = True
sfttrainer_args={}
# def formatting_func(example):
#     text = (f"<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n"
#             f"{example['instruction']}<|eot_id|><|start_header_id|>"
#             f"<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n"
#             f"{example['input']}<|eot_id|><|start_header_id|>"
#             f"assistant<|end_header_id|>\n\n{example['output']}<|eot_id|>")
#     return {"text" : text}
def formatting_func(example):
    text = (f"{example['instruction']} {example['input']} {example['output']}")
    return {"text" : text}
if not is_use_local:
    dataset = load_dataset(dataset_id, split='train[:100]')
    # Truy cập từng tập dữ liệu
    train_dataset = dataset["train"]
    eval_dataset = dataset["train"]

    if "input_ids" in  train_dataset.features.keys():
        print(train_dataset.features)
    elif "text" in  train_dataset.features.keys():
        print(train_dataset.features)
        sfttrainer_args={
            "dataset_text_field":"text"
        }
    elif "instruction" in  train_dataset.features.keys() and  "input" in  train_dataset.features.keys() and  "output" in  train_dataset.features.keys():
        print(train_dataset.features)
        sfttrainer_args={
            formatting_func:formatting_func,
            "dataset_text_field":"text"
        }
  
else:
    # Load dataset từ thư mục local
    dataset = load_dataset(
        "json", 
        data_files={
            "train": f"{dataset_id}/train_data.json",
            "test": f"{dataset_id}/test_data.json"
        }
    )

    # Truy cập từng tập dữ liệu
    train_dataset = dataset["train"]
    eval_dataset = dataset["test"]
    if "input_ids" in  train_dataset.features.keys():
        print(train_dataset.features)
    elif "text" in  train_dataset.features.keys():
        print(train_dataset.features)
        sfttrainer_args={
            "dataset_text_field":"text"
        }
    elif "instruction" in  train_dataset.features.keys() and  "input" in  train_dataset.features.keys() and  "output" in  train_dataset.features.keys():
        print(train_dataset.features)
        sfttrainer_args={
            formatting_func:formatting_func,
            "dataset_text_field":"text"
        }
bnb_config = BitsAndBytesConfig(
        load_in_4bit=False,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=True,
)
#, attn_implementation=attn_implementation
# quantization_config=bnb_config,
model = AutoModelForCausalLM.from_pretrained(
          model_name,  device_map={"": 0}, trust_remote_code=True
)

# print(model)
# model = prepare_model_for_kbit_training(model)
model.enable_input_require_grads()
peft_config = LoraConfig(
        lora_alpha=16,
        lora_dropout=0.05,
        r=16,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules= "all-linear"
)

training_arguments = TrainingArguments(
        output_dir="./",
        eval_strategy="steps",
        do_eval=True,
        # optim="paged_adamw_8bit",
        # per_device_train_batch_size=8,
        # gradient_accumulation_steps=4,
        # per_device_eval_batch_size=8,
        log_level="debug",
        save_strategy="epoch",
        logging_steps=100,
        learning_rate=1e-4,
        # fp16 = not torch.cuda.is_bf16_supported(),
        # bf16 = torch.cuda.is_bf16_supported(),
        eval_steps=100,
        num_train_epochs=1,
        warmup_ratio=0.1,
        lr_scheduler_type="linear",
        remove_unused_columns=False,
        report_to="tensorboard",
        push_to_hub = True,
        push_to_hub_model_id="deepseek-v3-1b",
        push_to_hub_token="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",
)
# https://stackoverflow.com/questions/78688141/how-to-choose-dataset-text-field-in-sfttrainer-hugging-face-for-my-llm-model

trainer = SFTTrainer(
        model=model,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        # peft_config=peft_config,
        **sfttrainer_args,
        # max_seq_length=512,
        tokenizer=tokenizer,
        args=training_arguments,
        dataset_kwargs={
                        "add_special_tokens": False,  # We template with special tokens
                        "append_concat_token": False, # No need to add additional separator token
                        'skip_prepare_dataset': True # skip the dataset preparation
                    },
)

trainer.train()
trainer.push_to_hub()
# save model
# MODEL_DIR = os.getenv('MODEL_DIR', './data/checkpoint')
# FINETUNED_MODEL_NAME = os.getenv('FINETUNED_MODEL_NAME',hf_model_id)
# chk_path = str(pathlib.Path(MODEL_DIR) / FINETUNED_MODEL_NAME)
# print(f"Model is trained and saved as {chk_path}")
# trainer.save_model(chk_path)
# push to hub

# free the memory again
del model
del trainer
torch.cuda.empty_cache()