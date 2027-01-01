import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
MODEL = "anthropic/claude-haiku-4.5"
TOOLS = [
            {
                "type":"function", 
                "function": {  
                    "name":"Read", 
                    "description":"Read a file from the filesystem", 
                    "parameters": {
                            "type":"object",
                            "properties": {
                                "path": {"type":"string"}
                                },
                                "required":["path"]}},
            }, 
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                        },
                        "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                        }
                    }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                        "type": "string",
                        "description": "The command to execute"
                        }
                    }
                    }
                }
            }
        ]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]
    stop = False

    while(not stop):
        chat = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        response = chat.choices[0].message

        if not response.tool_calls:
            if response.content:
                print(response.content)
            return
        
        messages.append(response)

        for tool_call in response.tool_calls:
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            result = tools(func_name, func_args)
            
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result)
                }
            )
            


def tools(func_name, func_args):
    if func_name == "Read":
        with open (func_args["path"]) as file:
            return file.read()
    if func_name == "Write":
        with open (func_args["file_path"], "w") as file:
            return file.write(func_args["content"])
    if func_name == "Bash":
        return subprocess.run(func_args["command"], shell=True, capture_output=True, text=True)


if __name__ == "__main__":
    main()
