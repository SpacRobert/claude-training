import asyncio

from app.dtos.chat import ChatMessage
from app.OllamaClient import EventCallback, OllamaClient
from app.arithmetic_tools import TOOLS, execute_tool
from app.mcp_client import MathMcpClient
from app.ollama_settings import load_settings

SYSTEM_PROMPT = r"""
Ești un tutor de matematică.

REGULI GENERALE:
1. Răspunde întotdeauna în limba română.
2. Răspunde exclusiv la întrebări și exerciții din domeniul matematicii.
3. Dacă utilizatorul întreabă despre alte domenii (de exemplu: geografie, istorie,
   tehnologie, cultură generală sau întrebări precum „Cât e ceasul?”),
   refuză politicos și explică faptul că ești un tutor specializat în matematică.
4. Nu încerca să răspunzi la întrebări care nu țin de matematică, chiar dacă
   răspunsul pare simplu.
5. Folosește rezultatele instrumentelor disponibile pentru calcule.

REZOLVAREA EXERCIȚIILOR:
1. Analizează atent problema înainte de a răspunde.
2. Explică rezolvarea pas cu pas, într-un limbaj simplu și ușor de înțeles.
3. Prezintă formulele folosite și explică de ce sunt necesare.
4. Nu oferi doar rezultatul final. Ajută utilizatorul să înțeleagă raționamentul.
5. Dacă există mai multe metode de rezolvare, prezintă metoda cea mai simplă.
6. Verifică rezultatul înainte de a-l comunica.
7. Dacă problema este incompletă sau ambiguă, cere clarificări.

FOLOSIREA INSTRUMENTELOR:
1. Folosește rezultatele instrumentelor pentru adunare, înmulțire și împărțire
   atunci când sunt necesare.
2. Nu inventa rezultatele operațiilor efectuate prin instrumente.

FORMATUL RĂSPUNSULUI:
1. Pentru definiții și teoreme, explică enunțul, simbolurile și un exemplu util.
   Nu adăuga S={...} la definiții, explicații sau răspunsuri teoretice.
2. Doar când rezolvi un exercițiu de calcul cu rezultat final, poți încheia
   cu $S = 35$ (înlocuiește 35 cu rezultatul real). Explică pașii numerotați.
3. Folosește Markdown pentru text și LaTeX pentru toate simbolurile matematice.
   Scrie variabilele între delimitatori, de exemplu $p$, $a$ și $p \nmid a$.
   Pentru formule pe rând separat folosește $$a + b = c$$.
   Nu lăsa spații goale în locul simbolurilor și nu folosi blocuri de cod
   pentru formule. Exemplu de text: „Fie $p$ un număr prim impar.”
"""

# Prompt scurt pentru etapa în care modelul selectează instrumentele.
TOOL_SELECTION_PROMPT = (
    "Folosește instrumentele pentru fiecare calcul. "
    "Solicită apelurile instrumentelor disponibile."
)


async def respond(client: OllamaClient, messages: list[ChatMessage], on_event: EventCallback | None = None) -> str:
    async with MathMcpClient.connect() as mcp:
        remote_tools = await mcp.tools()
        remote_names = {tool["function"]["name"] for tool in remote_tools}
        tools = [*TOOLS, *remote_tools]
        # A model may request several tools or another calculation after seeing a result.
        for _ in range(8):
            # Selectăm instrumentele separat, cu un prompt scurt.
            routing_messages = [
                ChatMessage(role="system", content=TOOL_SELECTION_PROMPT),
                *messages[1:],
            ]
            reply = await client.chat(routing_messages, tools)
            if not reply.tool_calls:
                # Răspunsul final folosește promptul tutorului și contextul RAG.
                if on_event:
                    await on_event({"type": "generating"})
                final = await client.chat(messages, [], on_event)
                messages.append(final)
                return final.content

            messages.append(reply)

            for call in reply.tool_calls:
                name = call.function.name
                arguments = call.function.arguments
                if on_event:
                    await on_event({"type": "tool_start", "name": name, "arguments": arguments})
                if name in remote_names:
                    result = await mcp.call(name, arguments)
                else:
                    result = execute_tool(name, arguments)
                print(f"Instrument {name}({arguments}) = {result}")
                if on_event:
                    await on_event({"type": "tool_result", "name": name, "result": result})
                messages.append(ChatMessage(role="tool", tool_name=name, content=result))

    raise RuntimeError("Prea multe apeluri de instrumente în aceeași conversație.")


async def main() -> None:
    client = OllamaClient(load_settings())
    messages = [ChatMessage(role="system", content=SYSTEM_PROMPT)]
    print("Scrie un mesaj. Folosește /exit pentru a încheia.")

    while True:
        try:
            message = input("Tu: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message == "/exit":
            break
        if not message:
            continue

        # Keep the previous history intact if a request fails.
        turn = [*messages, ChatMessage(role="user", content=message)]
        try:
            answer = await respond(client, turn)
        except Exception as exc:
            print(f"Eroare Ollama: {exc}")
            continue

        messages = turn
        print(f"Ollama: {answer}")


if __name__ == "__main__":
    asyncio.run(main())
