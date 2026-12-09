"""All three steps in one go: harvest -> resolve -> stats.

Run: uv run python pipeline/run.py [--config config.toml]
"""

import config
import harvest
import resolve
import stats

if __name__ == "__main__":
    cfg = config.load()
    print(f"config: {cfg.source}")
    for step in (harvest, resolve, stats):
        print(f"\n== {step.__name__} ==")
        step.main(cfg)
