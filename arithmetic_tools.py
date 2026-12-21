from pydantic import BaseModel, ConfigDict


class NumberArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    a: float
    b: float


def add_numbers(a: float, b: float) -> float:
    return a + b


def multiply_numbers(a: float, b: float) -> float:
    return a * b


# Only these functions can be called by the model.
FUNCTIONS = {
    "add_numbers": add_numbers,
    "multiply_numbers": multiply_numbers,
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
        ("multiply_numbers", "Înmulțește două numere."),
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
