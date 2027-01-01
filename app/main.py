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

    messages = [{"role": "user", "content": args.p}]
    stop = False

    while(not stop):
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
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

        response = chat.choices[0].message

        message_dictionary = {"role": response.role, "content": response.content}

        if hasattr(response, "tool_calls") and response.tool_calls:
            for tool_call in response.tool_calls:
                message_dictionary["tool_calls"] = [tool_call]
        
        messages.append(message_dictionary)

        if chat.choices[0].finish_reason == "stop":
            break

        if not message_dictionary.get("tool_calls"):
            print(response.content)
            break

        for tool_call in message_dictionary.get("tool_calls"):
            func_name = tool_call.function.name
            func_args = json.loads(tool_call.function.arguments)

            result = tools(func_name, func_args)
            
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": str(result)
                }
            )
            


def tools(func_name, func_args):
    if func_name == "READ":
        with open (func_args["path"]) as file:
            return file.read()



if __name__ == "__main__":
    main()
