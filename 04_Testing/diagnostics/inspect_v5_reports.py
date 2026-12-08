import pathlib
import json

base = pathlib.Path(r"D:\PulseViper_XAU_AI\01_Data\VolumeMemory\StableMemoryV2\SessionValidationV5")
for cost in ["0_0", "0_1", "0_2", "0_5"]:
    p = base / f"838de3f0e65269c9_cost_{cost}" / "report.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    print(f"=== COST: {cost} ===")
    for model, m in d["nonoverlap_metrics"].items():
        print(f"  {model}: accuracy={m['accuracy']:.4f}, trades={m['hypothetical_trades']}, net_sum={m['net_price_sum']:.4f}, net_per_dec={m['net_price_per_decision']:.5f}")
