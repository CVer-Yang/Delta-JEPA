# Delta JEPA

**Future latent changes for robot action refinement**

Delta JEPA predicts a 16-action chunk, rolls the visual latent forward in four groups of four actions, and uses attention over the predicted changes to correct the chunk. The controller executes the first nine actions before replanning. The policy uses a wrist camera, end-effector pose, and CLIP instruction embeddings.

[![Delta JEPA on LIBERO and LIBERO-Plus](docs/assets/Delta-JEPA.gif)](docs/assets/Delta-JEPA.mp4)

[Side-by-side video](docs/assets/Delta-JEPA.mp4) · [LIBERO wrist camera](docs/assets/LIBERO.mp4) · [LIBERO-Plus wrist camera](docs/assets/LIBERO-Plus.mp4) · [Rollout records](docs/assets/rollouts.json)

The clips show selected successful simulations at 1.5× speed. The left side shows LIBERO and the right shows LIBERO-Plus with changes in object layout, texture, lighting, or viewpoint. The [interactive site](docs/index.html) runs locally in a browser after cloning. It includes synchronized videos at selectable speeds.

| LIBERO | LIBERO-Plus |
| --- | --- |
| [![LIBERO](docs/assets/LIBERO-cover.jpg)](docs/assets/LIBERO.mp4) | [![LIBERO-Plus](docs/assets/LIBERO-Plus-cover.jpg)](docs/assets/LIBERO-Plus.mp4) |

## LIBERO results

Each policy was evaluated at epoch 44 with 50 trials per task across 40 tasks. These scores apply to standard LIBERO. The LIBERO-Plus videos are qualitative examples.

| Model | Full parameters | Spatial | Object | Goal | LIBERO-10 | Overall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Delta JEPA V1 | 70.90M | 98.6% | 99.0% | 94.2% | 90.8% | 95.65% |
| Delta JEPA | 72.77M | 99.6% | 99.6% | 97.6% | 94.8% | **97.90%** |

Delta JEPA completed 1,958 of 2,000 trials. The count includes 30,720 frozen task embedding values. The CLIP text encoder runs separately. Delta JEPA uses the future predictor at inference.

[Task scores](docs/assets/results.csv) · [Parameter counts](docs/assets/parameters.csv) · [Results graphic](docs/assets/highlights.png)

## Code and attribution

This is an independent extension of [Roll-JEPA](https://github.com/teee000/Roll-JEPA/tree/d28ba84fb8c3b9c050737dea12d4a5d9e40c422e) by Fan Yang and colleagues. We build on its training loop, future predictor, LIBERO loader and evaluation code. Credit the original authors when using their work.

- [Action refiner](models/refiner.py) implements the attention and residual update.
- [Language features](models/language.py) prepares the task embeddings.
- [Integration patch](delta_jepa.patch) connects the refiner, ResNet-152, loss terms and optimizer to the pinned upstream revision.
- [Configurations](configs) define the V1 and V2 runs. [Plus evaluation](scripts/eval_plus.py) handles the variant instructions.

The repository provides additions and a patch. The setup script fetches the pinned upstream revision and verifies the files before and after patching. Upstream code, model weights, datasets and benchmark assets remain subject to their respective terms. Training data and checkpoints are not included.

## Reproduction

Use Git, Python 3.10, a compatible CUDA build of PyTorch and torchvision, and the [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO) simulation environment. The commands below assume Bash. Install the simulator and its compatible dependencies first. Start in the root of this repository.

```bash
python scripts/prepare.py
cd runtime
python -m pip install omegaconf tqdm h5py imageio imageio-ffmpeg opencv-python transformers tokenizers huggingface_hub
export PYTHONPATH="$PWD:$LIBERO_HOME:${PYTHONPATH:-}"
export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
```

For offline assembly use `python scripts/prepare.py --source /path/to/pinned/Roll-JEPA`. Set `LIBERO_HOME` to the simulator checkout and `LIBERO_CONFIG_PATH` to its configured directory. Use the upstream [data preparation instructions](https://github.com/teee000/Roll-JEPA/blob/d28ba84fb8c3b9c050737dea12d4a5d9e40c422e/README.md) to render the pre-action 224 × 224 HDF5 demonstrations. Link the directory containing the four converted suite folders as `runtime/data224`, or edit both YAML files. For a different dataset, recompute the normalization statistics.

### Train

Run the remaining commands inside `runtime`. The first feature extraction downloads the CLIP tokenizer and text weights if uncached. The visual backbone uses torchvision pretrained weights. Delta JEPA initializes from the V1 epoch 8 checkpoint.

```bash
python -m models.language
python train_delta_jepa.py --config configs/delta_jepa_v1.yaml --run_name delta_jepa_v1 --seed 8
python train_delta_jepa.py --config configs/delta_jepa.yaml --run_name delta_jepa --seed 8
```

### Evaluate

```bash
run=delta_jepa
for suite in libero_goal libero_spatial libero_object libero_10; do
  python eval_delta_jepa.py --config checkpoints/$run/config_roll_jepa.yaml \
    --checkpoint checkpoints/$run/checkpoint_epoch_44.pt --task_suite "$suite" \
    --num_workers 2 --num_trials 50 --seed 8 --no_video
done
```

For LIBERO-Plus use a separate environment with its benchmark package, task classification JSON, BDDL files and initial states. Point `LIBERO_HOME`, `LIBERO_CONFIG_PATH` and `PYTHONPATH` at that installation. Run `python scripts/eval_plus.py libero_spatial` and repeat for the other suites. This script uses the first initial state per variant and saves JSONL records. Only load trusted checkpoint files.
