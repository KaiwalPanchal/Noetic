"""Optional local evaluation only. Never download assets or execute model code."""
from pathlib import Path
from time import perf_counter


class LocalModel:
    def __init__(self, path: Path, device: str):
        import torch
        import transformers

        if not path.is_dir():
            raise ValueError("Expected a local model directory")
        start = perf_counter()
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = transformers.AutoModelForCausalLM.from_pretrained(
            path, local_files_only=True, use_safetensors=True,
            dtype=torch.float16 if device == "cuda" else torch.float32,
        ).to(device).eval()
        self.info = dict(model=path.name, architecture=self.model.config.model_type,
                         torch=str(torch.__version__), transformers=transformers.__version__,
                         device=device, load_s=round(perf_counter() - start, 3))

    def generate(self, prompt: str, limit: int):
        start = perf_counter()
        chat = self.tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False,
            add_generation_prompt=True, enable_thinking=False,
        )
        inputs = self.tokenizer(chat, return_tensors="pt", add_special_tokens=False).to(self.model.device)
        size = inputs.input_ids.shape[1]
        result = self.model.generate(**inputs, max_new_tokens=limit, do_sample=False,
                                     max_time=90, pad_token_id=self.tokenizer.eos_token_id)
        tokens = result[0, size:].tolist()
        answer = self.tokenizer.decode(tokens, skip_special_tokens=True).strip()
        eos = self.model.generation_config.eos_token_id
        finished = bool(tokens) and tokens[-1] in (eos if isinstance(eos, list) else [eos])
        return dict(answer=answer, input_tokens=size, output_tokens=len(tokens),
                    seconds=round(perf_counter() - start, 3),
                    status="empty" if not answer else "ok" if finished else "incomplete")
