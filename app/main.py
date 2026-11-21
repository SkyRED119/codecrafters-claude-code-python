import argparse
import os
import sys
import json

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[
            {
                "type":"function", 
                "function": {  
                    "name":"READ", 
                    "description":"Read a file from the filesystem", 
                    "parameters": {
                            "type":"object",
                            "properties": {
                                "path": {"type":"string"}
                                },
                                "required":["path"]}},
             }]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    if chat.choices[0].message.content:
        print(chat.choices[0].message.content)

    for tool_call in chat.choices[0].message.tool_calls or []:
        func_name = tool_call.function.name
        func_args = json.loads(tool_call.function.arguments)

        if func_name == "READ":
            with open (func_args["path"]) as file:
                print(file.read())



if __name__ == "__main__":
    main()
