import contextlib
import io
import json
import os
import sys
from pathlib import Path

import libero
import torch

libero.__path__.insert(0, str(Path(os.environ['LIBERO_HOME']) / 'libero'))
from eval_roll_jepa import MAX_STEPS, LiberoJEPA5BPTTEvaluator, create_libero_env, set_seed


def evaluate(suite):
    set_seed(8)
    root = Path('checkpoints') / os.environ.get('PLUS_RUN_NAME', 'delta_jepa')
    classification = Path(os.environ['LIBERO_HOME']) / 'libero/libero/benchmark/task_classification.json'
    categories = {entry['name']: entry['category'] for entry in json.loads(classification.read_text())[suite]}
    with contextlib.redirect_stdout(io.StringIO()):
        evaluator = LiberoJEPA5BPTTEvaluator(root / 'config_roll_jepa.yaml',
                                            root / 'checkpoint_epoch_44.pt', suite, 8)
    tasks = evaluator.task_suite
    if set(tasks.get_task_names()) != set(categories) or len(categories) != tasks.n_tasks:
        raise ValueError('Plus task inventory mismatch')
    report_dir = Path('log') / root.name
    report_dir.mkdir(parents=True, exist_ok=True)
    report = report_dir / f'plus44_{suite}.jsonl'
    done = {json.loads(line)['name'] for line in report.read_text().splitlines()} if report.exists() else set()
    variant_ids = {}
    if evaluator.config.model.get("clip_features"):
        from models.language import encode_text

        variants = [task for task in tasks.tasks if task.name not in done
                    and categories[task.name] == 'Language Instructions']
        if variants:
            original = evaluator.model.task_embedding.weight.detach()
            vectors = encode_text([task.language for task in variants]).to(original)
            variant_ids = {task.name: len(original) + offset for offset, task in enumerate(variants)}
            evaluator.model.task_embedding = torch.nn.Embedding.from_pretrained(
                torch.cat([original, vectors]), freeze=True
            )
    print(suite, tasks.n_tasks, 'variants, already completed:', len(done))
    for index, task in enumerate(tasks.tasks):
        if task.name in done:
            continue
        base = max((name for name in evaluator.task_names if task.name.startswith(name + '_')), key=len)
        initial = tasks.get_task_init_states(index)[0]
        env, _ = create_libero_env(task, resolution=evaluator.config.inference.render_resolution)
        try:
            condition = variant_ids.get(task.name, evaluator.task_names.index(base))
            success, _ = evaluator.run_episode(env, condition, initial,
                                               MAX_STEPS[suite], save_video=False)
        finally:
            env.close()
        row = dict(name=task.name, base=base, category=categories[task.name], success=bool(success))
        if task.name in variant_ids:
            row['instruction'] = task.language
        with report.open('a') as stream:
            print(json.dumps(row), file=stream)
        print(index + 1, tasks.n_tasks, row)


if __name__ == '__main__':
    evaluate(sys.argv[1])
