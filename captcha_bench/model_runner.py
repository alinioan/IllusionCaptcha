import os
import torch
from dotenv import load_dotenv
from huggingface_hub import login
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig


class LocalVLM:
    def __init__(self, model_id: str = "google/gemma-3-12b-it"):
        load_dotenv()
        token = os.getenv("HF_TOKEN")
        if not token:
            raise ValueError("HF_TOKEN not found. Check your .env file.")
        login(token=token)

        q_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        print(f"Loading processor for {model_id}...")
        self.processor = AutoProcessor.from_pretrained(model_id)

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA not available! Install the CUDA version of PyTorch.")
        print(f"Using GPU: {torch.cuda.get_device_name(0)}")
        print(f"Loading model {model_id}...")
        self.model = AutoModelForImageTextToText.from_pretrained(
            model_id,
            quantization_config=q_config,
            device_map={"": 0},  # Forces everything onto Nvidia GPU 0
        )
        print("Model loaded!")

    def predict(self, images: list[Image.Image], prompt_text: str, max_new_tokens: int = 128) -> str:
        content = [{"type": "image"} for _ in images] + [{"type": "text", "text": prompt_text}]
        messages = [{"role": "user", "content": content}]

        chat_prompt = self.processor.apply_chat_template(messages, add_generation_prompt=True)
        inputs = self.processor(images=images, text=chat_prompt, return_tensors="pt").to(self.model.device)

        with torch.no_grad():
            outputs = self.model.generate(**inputs, max_new_tokens=max_new_tokens)

        gen_ids = outputs[0][inputs["input_ids"].shape[-1]:]
        text = self.processor.decode(gen_ids, skip_special_tokens=True).strip()

        del inputs, outputs
        torch.cuda.empty_cache()
        return text