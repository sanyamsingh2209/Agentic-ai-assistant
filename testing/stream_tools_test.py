import os
import json

from openai import OpenAI
from dotenv import load_dotenv
from types import SimpleNamespace

from tools import TOOLS

load_dotenv()

client=OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)
stream=client.chat.completions.create(
    model=os.getenv("MODEL"),
    tools=TOOLS,
    messages=[
        {
            "role":"user",
            "content":"Tell me the weather of pune and weather of delhi."
        }
    ],
    stream=True
)
calls={}

for chunk in stream:
    if not chunk.choices:
        continue

    delta=chunk.choices[0].delta
    
    if delta.tool_calls:
        for tc in delta.tool_calls:
            obj=calls.setdefault(
                tc.index,
                SimpleNamespace(
                    id=None,
                    function=SimpleNamespace(
                        name="",
                        arguments=""
                        )
                ),
            )
            if tc.id:
                obj.id=tc.id
            if tc.function and tc.function.name:
                obj.function.name+=tc.function.name
            if tc.function and tc.function.arguments:
                obj.function.arguments+=tc.function.arguments

print()

calls_list=[]
for key in sorted(calls):
    calls_list.append(calls[key])

for call in calls_list:
    print("Tool name:", call.function.name)
    print("tool arguments:", call.function.arguments)
    print("Paresed arguments", json.loads(call.function.arguments))