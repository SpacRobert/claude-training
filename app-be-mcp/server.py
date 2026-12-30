from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Math tools")


@mcp.tool()
def multiply_numbers(a: float, b: float) -> float:
    """Înmulțește două numere."""
    return a * b


@mcp.tool()
def divide_numbers(a: float, b: float) -> float:
    """Împarte primul număr la al doilea."""
    if b == 0:
        raise ValueError("Împărțirea la zero nu este definită.")
    return a / b


if __name__ == "__main__":
    mcp.run(transport="stdio")
