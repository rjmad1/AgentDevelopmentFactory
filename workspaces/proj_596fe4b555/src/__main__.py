"""CLI Entrypoint for build_a_domain_agnostic_knowle."""
import sys
import json
from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m build_a_domain_agnostic_knowle <input_path> [output_dir] [query_text]")
        sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "artifacts"
    q = sys.argv[3] if len(sys.argv) > 3 else None
    try:
        res = run_agent(inp, out, q)
        print(json.dumps(res, indent=2))
    except Exception as e:
        print(f"Agent Execution Error: {e}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
