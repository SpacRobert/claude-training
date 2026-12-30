from pydantic import BaseModel, ConfigDict


class NumberArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    a: float
    b: float


def add_numbers(a: float, b: float) -> float:
    return a + b


# Local tools. Multiplication and division are provided by the MCP server.
FUNCTIONS = {
    "add_numbers": add_numbers,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": NumberArguments.model_json_schema(),
        },
    }
    for name, description in [
        ("add_numbers", "Adună două numere."),
    ]
]


def execute_tool(name: str, arguments: dict) -> str:
    if name not in FUNCTIONS:
        return "Eroare: funcție necunoscută."
    try:
        args = NumberArguments.model_validate(arguments)
        return str(FUNCTIONS[name](args.a, args.b))
    except ValueError as exc:
        return f"Eroare la argumente: {exc}"
