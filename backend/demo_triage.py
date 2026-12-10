"""Print the allocation demo without running the API server."""

from argparse import ArgumentParser

from app.routers.demo import compare_triage


def main() -> None:
    """Print a comparison table for each requested scenario."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("available", nargs="?", type=int, help="available water in liters")
    args = parser.parse_args()
    result = compare_triage(args.available)
    scenarios = result if isinstance(result, list) else [result]
    for index, scenario in enumerate(scenarios):
        if index:
            print()
        print(f"{scenario['label']} ({scenario['available_liters']} L)")
        print("field | need | normal (liters, %) | smart (liters, %) | flag | reason_ar")
        for field in scenario["fields"]:
            normal, smart = field["normal"], field["smart"]
            flag = "⏸" if smart["deferred"] else "❌" if smart["below_min"] else ""
            print(
                f"{field['name']} | {field['need']} | {normal['liters']}, {normal['pct']:.1f}%"
                f" | {smart['liters']}, {smart['pct']:.1f}% | {flag} | {field['reason_ar']}"
            )
        print(scenario["summary_ar"])


if __name__ == "__main__":
    main()
