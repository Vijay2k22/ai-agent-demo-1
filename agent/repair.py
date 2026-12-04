import ast
import html
import json
import re
import subprocess
import sys
from pathlib import Path


def settings(source):
    return {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.parse(source, filename="app/site.py").body
    }


def validate(source):
    values = settings(source)
    if values["ENVIRONMENT"] != "demo":
        raise ValueError('ENVIRONMENT must be "demo"')
    return values


def repair(source):
    try:
        settings(source)
    except SyntaxError:
        fixed, count = re.subn(r'^(VERSION = "[^"\n]*)$', r'\1"', source, flags=re.M)
        if count != 1:
            raise
        validate(fixed)
        return "missing_quote", fixed
    if settings(source)["ENVIRONMENT"] == "qa":
        fixed, count = re.subn(r'^ENVIRONMENT = "qa"$', 'ENVIRONMENT = "demo"', source, flags=re.M)
        if count == 1:
            validate(fixed)
            return "environment_mismatch", fixed
    raise ValueError("No supported demo error found")


def diagnose(issue):
    fixes = {
        "missing_quote": 'The VERSION string lacks its closing double quote. Add that quote.',
        "environment_mismatch": 'The ENVIRONMENT is "qa" and the deployment requires "demo". Restore "demo".',
    }
    message = [{"role": "user", "content": [{"text": (
        f"Explain in two short sentences why this deployment failed and how to fix it. {fixes[issue]}"
    )}]}]
    result = subprocess.check_output([
        "aws", "bedrock-runtime", "converse", "--region", "us-east-1",
        "--model-id", "amazon.nova-lite-v1:0", "--messages", json.dumps(message),
        "--query", "output.message.content[0].text", "--output", "text",
    ], text=True)
    print(result.strip())


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "diagnose":
        diagnose(sys.argv[2])
    else:
        source = Path(sys.argv[2]).read_text()
        if mode == "render":
            values = validate(source)
            title, version = (html.escape(values[key]) for key in ("TITLE", "VERSION"))
            print(f'<!doctype html><meta charset="utf-8"><title>{title}</title>')
            print(f"<h1>{title}</h1><h2>{version}</h2><!-- {sys.argv[3]} -->")
        elif mode == "plan":
            issue, fixed = repair(source)
            Path(sys.argv[3]).write_text(fixed)
            print(issue)
