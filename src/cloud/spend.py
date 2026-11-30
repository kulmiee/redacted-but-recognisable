# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Track money spent on the cloud API and stop before the budget is exceeded.

Every paid call is appended to logs/spend.csv, so the total survives restarts.
"""
import csv
from datetime import datetime

import config


class BudgetExceeded(Exception):
    """Raised BEFORE a call that could push spending over the budget."""


def cost_gbp(model, input_tokens, output_tokens):
    price_in, price_out = config.PRICES_USD_PER_MTOK[model]
    usd = input_tokens / 1e6 * price_in + output_tokens / 1e6 * price_out
    return usd * config.GBP_PER_USD


def total_spent():
    spend_file = config.SPEND_FILE
    if not spend_file.exists():
        return 0.0
    with open(spend_file) as f:
        return sum(float(row["cost_gbp"]) for row in csv.DictReader(f))


def check_budget(model, prompt_chars):
    """Refuse the call if the WORST case (long prompt + maximum output) would break the budget."""
    worst = cost_gbp(model, prompt_chars // 3 + 100, config.MAX_OUTPUT_TOKENS)
    spent, budget = total_spent(), config.BUDGET_GBP
    if spent + worst > budget:
        raise BudgetExceeded(f"Spent £{spent:.2f}; this call could cost up to £{worst:.3f}; budget £{budget:.2f}")


def record(model, input_tokens, output_tokens, purpose):
    spend_file = config.SPEND_FILE
    cost = cost_gbp(model, input_tokens, output_tokens)
    spend_file.parent.mkdir(parents=True, exist_ok=True)
    new = not spend_file.exists()
    with open(spend_file, "a", newline="") as f:
        writer = csv.writer(f)
        if new:
            writer.writerow(["time", "model", "purpose", "input_tokens", "output_tokens", "cost_gbp"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), model, purpose,
                         input_tokens, output_tokens, f"{cost:.6f}"])
    return cost
