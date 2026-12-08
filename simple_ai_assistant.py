import os
from types import SimpleNamespace

from openai import OpenAI
from dotenv import load_dotenv

from tools import TOOLS, run_tool
from Utilities.utilities import log

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

model = os.getenv("MODEL")

messages = []
MAX_STEPS = 5

messages.append(
    {
        "role": "system",
        "content": "Act like a very humble agent and respond always under 20 words."
    }
)

while True:
    user_input = input("\nYou: ").strip()

    if user_input.lower() in ["exit", "quit", "bye", "goodbye"]:
        print("Goodbye!")
        break

    if not user_input:
        continue

    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    for step in range(MAX_STEPS):

        stream_response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            stream=True,
            temperature=0
        )

        assistant_content = ""
        calls = {}
        printed_prefix = False
        finish_reason = None

        for chunk in stream_response:

            if not chunk.choices:
                continue

            choice = chunk.choices[0]
            delta = choice.delta

            if choice.finish_reason:
                finish_reason = choice.finish_reason

            if delta.content:
                if not printed_prefix:
                    print("Assistant: ", end="", flush=True)
                    printed_prefix = True

                assistant_content += delta.content
                print(delta.content, end="", flush=True)

            if delta.tool_calls:

                for tc in delta.tool_calls:

                    obj = calls.setdefault(
                        tc.index,
                        SimpleNamespace(
                            id=None,
                            type="function",
                            function=SimpleNamespace(
                                name="",
                                arguments=""
                            )
                        )
                    )

                    if tc.id:
                        obj.id = tc.id

                    if tc.type:
                        obj.type = tc.type

                    if tc.function and tc.function.name:
                        obj.function.name += tc.function.name

                    if tc.function and tc.function.arguments:
                        obj.function.arguments += tc.function.arguments

        if printed_prefix:
            print()

        calls_list = [
            calls[index]
            for index in sorted(calls)
        ]

        log(
            f"Step {step + 1}: model requested "
            f"{len(calls_list)} tool calls; "
            f"finish_reason={finish_reason}"
        )

        if calls_list:

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_content or None,
                    "tool_calls": [
                        {
                            "id": call.id,
                            "type": call.type,
                            "function": {
                                "name": call.function.name,
                                "arguments": call.function.arguments
                            }
                        }
                        for call in calls_list
                    ]
                }
            )

            for tools_call in calls_list:

                result = run_tool(tools_call)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tools_call.id,
                        "content": str(result)
                    }
                )

            continue

        if assistant_content:

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_content
                }
            )

            break

        log(
            f"Model returned neither text nor tool calls. "
            f"finish_reason={finish_reason}"
        )

        fallback = "Sorry, I couldn't generate a response. Please try again."

        messages.append(
            {
                "role": "assistant",
                "content": fallback
            }
        )

        print("Assistant: " + fallback)
        break

    else:
        fallback = "Sorry, I could not finish this within the step limit."

        messages.append(
            {
                "role": "assistant",
                "content": fallback
            }
        )

        print("Assistant: " + fallback)