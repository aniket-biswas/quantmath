"""
Market-making game.

The hidden value is the sum of N dice. Each round you quote a bid and an ask. A bot trades
against you: half the time it has peeked at the next die (an *informed* trader), otherwise it
trades on its own noisy guess. After each round one die is revealed. At the end your position
is settled at the true sum.

Teaching points: centre on fair value, keep the width honest, and notice when an informed
trader keeps hitting one side (adverse selection).
"""


def new_game(rng, dice):
    return {
        "dice": dice,
        "values": [rng.randint(1, 6) for _ in range(dice)],
        "informed": [rng.random() < 0.5 for _ in range(dice)],
        "noise": [round(rng.gauss(0, 1), 3) for _ in range(dice)],
        "round": 0,
        "cash": 0.0,
        "position": 0,
        "history": [],
        "done": False,
    }


def fair_value(game, revealed=None):
    k = game["round"] if revealed is None else revealed
    return sum(game["values"][:k]) + 3.5 * (game["dice"] - k)


def max_width(game):
    """Allowed spread: 1 + number of unknown dice (4, 3, 2 for three dice)."""
    return 1 + game["dice"] - game["round"]


def public_state(game):
    k = game["round"]
    return {
        "dice": game["dice"],
        "round": k + 1,
        "rounds": game["dice"],
        "revealed": game["values"][:k],
        "max_width": max_width(game),
        "position": game["position"],
        "cash": round(game["cash"], 2),
        "history": game["history"],
        "done": game["done"],
    }


def validate_quote(game, bid, ask):
    if bid is None or ask is None:
        return "Enter both a bid and an ask."
    if ask <= bid:
        return "Your ask must be above your bid."
    if ask - bid > max_width(game) + 1e-9:
        return f"Spread too wide: the maximum this round is {max_width(game)}."
    lo, hi = game["dice"], 6 * game["dice"]
    if bid < lo - 1 or ask > hi + 1:
        return f"Quotes must be between {lo - 1} and {hi + 1}."
    return None


def apply_quote(game, bid, ask):
    """Bot reacts to the quote, one die is revealed. Returns the round record."""
    k = game["round"]
    fair = fair_value(game)
    known = sum(game["values"][:k])
    unknown = game["dice"] - k
    informed = game["informed"][k] and unknown >= 1
    if informed:
        est = known + game["values"][k] + 3.5 * (unknown - 1) + 0.5 * game["noise"][k]
    else:
        est = known + 3.5 * unknown + 1.5 * game["noise"][k]

    trade, size, price = "none", 0, None
    if est > ask + 0.25:
        size = 1 + (est - ask >= 1) + (est - ask >= 2)
        trade, price = "bot_buys", ask
        game["cash"] += ask * size
        game["position"] -= size
    elif est < bid - 0.25:
        size = 1 + (bid - est >= 1) + (bid - est >= 2)
        trade, price = "bot_sells", bid
        game["cash"] -= bid * size
        game["position"] += size

    revealed = game["values"][k]
    record = {
        "round": k + 1, "bid": bid, "ask": ask, "width": round(ask - bid, 2), "fair": fair,
        "centred": bid <= fair <= ask, "trade": trade, "size": size, "price": price,
        "informed": informed, "revealed": revealed, "position": game["position"],
    }
    game["history"].append(record)
    game["round"] += 1
    if game["round"] >= game["dice"]:
        finish(game)
    return record


def finish(game):
    total = sum(game["values"])
    pnl = game["cash"] + game["position"] * total
    trades = [h for h in game["history"] if h["size"]]
    for h in trades:
        h["trade_pnl"] = round((total - h["price"]) * h["size"] if h["trade"] == "bot_sells" else (h["price"] - total) * h["size"], 2)
    picked_off = [h for h in trades if h["informed"] and h["trade_pnl"] < 0]
    game.update({
        "done": True,
        "total": total,
        "pnl": round(pnl, 2),
        "avg_width": round(sum(h["width"] for h in game["history"]) / len(game["history"]), 2),
        "centred_pct": round(100 * sum(h["centred"] for h in game["history"]) / len(game["history"])),
        "n_trades": len(trades),
        "picked_off": len(picked_off),
    })
    return game


def describe_trade(h):
    if h["trade"] == "bot_buys":
        return f"Bot bought {h['size']} at your ask {h['price']:g}: you're now short."
    if h["trade"] == "bot_sells":
        return f"Bot sold {h['size']} at your bid {h['price']:g}: you're now long."
    return "No trade: the bot didn't like either side."


def lessons(game):
    out = []
    if game["centred_pct"] < 100:
        out.append("At least one quote didn't contain fair value. Compute revealed dice + 3.5 per unknown die before quoting.")
    if game["picked_off"]:
        out.append(f"An informed bot picked you off {game['picked_off']} time(s). When someone trades with size, they may know something: widen or move your quote.")
    if game["avg_width"] < 1.2 and game["n_trades"] >= game["dice"]:
        out.append("Very tight quotes get traded on a lot. Tight is good only when you're confident of fair value.")
    if game["n_trades"] == 0:
        out.append("Nobody traded. Your market may have been too wide to be useful: interviewers want you to make a real market.")
    if not out:
        out.append("Solid market making: centred quotes, sensible width, and you weren't picked off.")
    return out
