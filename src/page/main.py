from dotenv import load_dotenv
from google import genai

from page.tools import TOOL_SCHEMAS, WORKSPACE_ROOT, dispatch_tool

load_dotenv()

client = genai.Client()
MAX_TOOL_STEPS = 10

SYSTEM_INSTRUCTION = (
    "You are a coding assistant working in the current workspace. "
    "Always read a file before editing it and use edit_file_snippet for targeted changes."
)


def call_model(input_data, prev_id: str | None):
    return client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=input_data,
        previous_interaction_id=prev_id,
        stream=False,
        system_instruction=SYSTEM_INSTRUCTION,
        tools=TOOL_SCHEMAS,
    )


def main() -> None:
    previous_id: str | None = None
    print(f"Chat started in {WORKSPACE_ROOT}. Type 'exit' to quit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except EOFError, KeyboardInterrupt:
            print("\nGoodbye.")
            break

        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        turn_start_id = previous_id

        try:
            interaction = call_model(user_input, previous_id)
            previous_id = interaction.id

            for _ in range(MAX_TOOL_STEPS):
                tool_calls = [
                    s for s in (interaction.steps or []) if s.type == "function_call"
                ]
                if not tool_calls:
                    break

                tool_results = []
                for call in tool_calls:
                    print(f"[Calling {call.name}({call.arguments})]")
                    output = dispatch_tool(call.name, call.arguments)
                    tool_results.append(
                        {
                            "type": "function_result",
                            "name": call.name,
                            "call_id": call.id,
                            "result": [{"type": "text", "text": output}],
                        }
                    )

                interaction = call_model(tool_results, previous_id)
                previous_id = interaction.id

            if any(s.type == "function_call" for s in (interaction.steps or [])):
                previous_id = turn_start_id
                print(f"[Stopped after {MAX_TOOL_STEPS} tool steps.]\n")
                continue

            print(f"Gemini: {interaction.output_text or '[No text response]'}\n")
        except Exception as e:
            previous_id = turn_start_id
            print(f"[Error: {e}]\n")


if __name__ == "__main__":
    main()
