import json

from tools.calculator import CALCULATOR_TOOL, calculator

# To add a tool: create its file in tools/, then add it to both of these
TOOLS = [CALCULATOR_TOOL]
TOOL_FUNCTIONS = {"calculator": calculator}


def run_tool(name, arguments):
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Error: Unknown tool {name}"
    try:
        print(f"tool called = {name} {arguments}")
        answer = func(**json.loads(arguments))
        return str(answer)
    except Exception as e:
        return f"Error: {e}"
