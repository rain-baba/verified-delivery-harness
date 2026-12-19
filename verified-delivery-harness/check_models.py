"""Check the OpenRouter key and both models before a run: one tiny call each, cost shown.

    python check_models.py
"""
import asyncio
import os
from pathlib import Path

for line in (Path(__file__).parent / ".env").read_text().splitlines() if (Path(__file__).parent / ".env").exists() else []:
    if "=" in line and not line.strip().startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

import factory as F  # noqa: E402


async def main():
    led = F.Ledger("model-check", "local")
    for name, model in (("builder", F.BUILDER_MODEL), ("examiner", F.EXAMINER_MODEL)):
        try:
            out = await F.chat(led, f"check {name}", model, "Reply with JSON only.", 'Return {"ok": true}.', max_tokens=300)
            row = led.path.read_text(encoding="utf-8").splitlines()[-1]
            print(f"{name:9} {model:40} OK  {out}  ledger: {row[-160:]}")
        except Exception as e:  # noqa
            print(f"{name:9} {model:40} FAILED: {str(e)[:300]}")


asyncio.run(main())
