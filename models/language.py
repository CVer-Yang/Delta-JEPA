from pathlib import Path

import torch


@torch.inference_mode()
def encode_text(instructions):
    from tokenizers import Tokenizer
    from transformers import CLIPTextModelWithProjection

    from huggingface_hub import hf_hub_download
    tokenizer = Tokenizer.from_file(hf_hub_download("openai/clip-vit-large-patch14", "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.enable_padding(pad_id=0, pad_token="!")
    model = CLIPTextModelWithProjection.from_pretrained(
        "openai/clip-vit-large-patch14"
    ).eval()
    features = []
    for start in range(0, len(instructions), 32):
        tokens = tokenizer.encode_batch(instructions[start:start + 32])
        ids = torch.tensor([item.ids for item in tokens])
        mask = torch.tensor([item.attention_mask for item in tokens])
        if ids.size(1) > model.config.max_position_embeddings:
            raise ValueError("Instruction exceeds CLIP context length")
        embeddings = model(input_ids=ids, attention_mask=mask).text_embeds
        features.append(torch.nn.functional.normalize(embeddings) * embeddings.size(1) ** 0.5)
    result = torch.cat(features)
    if not torch.isfinite(result).all():
        raise ValueError("Invalid CLIP features")
    return result


if __name__ == "__main__":
    from libero.libero import benchmark

    instructions = {}
    for suite in ("libero_spatial", "libero_object", "libero_goal", "libero_10"):
        for task in benchmark.get_benchmark_dict()[suite]().tasks:
            instructions[task.name] = task.language
    features = encode_text(list(instructions.values()))
    if features.shape != (40, 768) or features.unique(dim=0).size(0) != 40:
        raise ValueError("Expected 40 distinct LIBERO instruction vectors")
    destination = Path("runs/libero_clip_l14.pt")
    destination.parent.mkdir(exist_ok=True)
    torch.save(dict(instructions=instructions, features=dict(zip(instructions, features))), destination)
    print(destination, features.shape)
