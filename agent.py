import json
import sys

from google import genai
from google.genai import types

from dotenv import load_dotenv
load_dotenv()

tasks = []

MODEL = "gemini-3.5-flash-lite"
MAX_STEPS = 4
USE_MOCK = "--mock" in sys.argv 
def add_task(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        return "Error: task title cannot be empty."
    title = title.strip()
    tasks.append(title)
    return f"Saved task: '{title}'"


def list_tasks() -> str:
    if not tasks:
        return "You have no tasks yet."
    lines = []
    for i, task in enumerate(tasks, start=1):
        lines.append(f"{i}. {task}")
    return "\n".join(lines)


TOOLS = {
    "add_task": add_task,
    "list_tasks": list_tasks,
}


# ---- Step 2: describe the tools to Gemini ----

add_task_declaration = {
    "name": "add_task",
    "description": "Save a new task or reminder. Use when the user wants to add or remember something.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "title": {"type": "STRING", "description": "The task text, e.g. 'Review the PR at 4 PM'"},
        },
        "required": ["title"],
    },
}

list_tasks_declaration = {
    "name": "list_tasks",
    "description": "Show all saved tasks. Use when the user wants to see their tasks or reminders.",
}

GEMINI_TOOLS = [{"function_declarations": [add_task_declaration, list_tasks_declaration]}]

SYSTEM_PROMPT = """You are a simple task assistant.
If the user wants to save a task, call add_task.
If the user wants to see their tasks, call list_tasks.
For anything else, answer directly without calling a tool."""

def ask_gemini(contents):
    client = genai.Client()  # reads GEMINI_API_KEY from your environment
    response = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=GEMINI_TOOLS,
            temperature=0,
        ),
    )
    return response.candidates[0].content

def ask_mock(contents):
    last_message = contents[-1]

    if last_message.parts[0].function_response:
        results = [part.function_response.response["result"] for part in last_message.parts]
        return types.Content(role="model", parts=[types.Part(text="\n".join(results))])

    prompt = last_message.parts[0].text
    lower = prompt.lower()
    parts = []
    if "remind" in lower or "add" in lower:
        title = prompt.split(" and ")[0]
        parts.append(types.Part(function_call=types.FunctionCall(name="add_task", args={"title": title})))
    if "list" in lower or "show" in lower:
        parts.append(types.Part(function_call=types.FunctionCall(name="list_tasks", args={})))
    if not parts:
        parts.append(types.Part(text="(mock) I can add tasks or list them."))
    return types.Content(role="model", parts=parts)


def ask_model(contents):
    if USE_MOCK:
        return ask_mock(contents)
    return ask_gemini(contents)

def run_tool(name, args):
    if name not in TOOLS:
        return f"Error: unknown tool '{name}'."
    try:
        return TOOLS[name](**(args or {}))
    except Exception as e:
        return f"Error: {e}"


def run_agent(user_prompt):
    trace = []

    if not user_prompt or not user_prompt.strip():
        return {"final_answer": "Please type a request.", "trace": trace}

    contents = [types.Content(role="user", parts=[types.Part(text=user_prompt)])]

    for step in range(1, MAX_STEPS + 1):
        try:
            reply = ask_model(contents)
        except Exception as e:
            return {"final_answer": f"LLM error: {e}", "trace": trace}

        contents.append(reply) 
        parts = reply.parts or []
        calls = [part.function_call for part in parts if part.function_call]

        
        if not calls:
            answer = "".join(part.text for part in parts if part.text)
            trace.append({"step": step, "type": "final_answer", "text": answer})
            return {"final_answer": answer, "trace": trace}

        
        results = []
        for call in calls:
            result = run_tool(call.name, call.args)
            trace.append({"step": step, "type": "tool_call", "tool": call.name,
                          "args": call.args or {}, "result": result})
            results.append(types.Part(function_response=types.FunctionResponse(
                id=call.id, name=call.name, response={"result": result})))

        
        contents.append(types.Content(role="user", parts=results))

    return {"final_answer": "Stopped: reached the step limit.", "trace": trace}


if __name__ == "__main__":
    mode = "mock" if USE_MOCK else "Gemini"
    print(f"Task agent ready ({mode} mode). Type 'quit' to exit.")
    while True:
        prompt = input("\nYou: ")
        if prompt.strip().lower() in ("quit", "exit"):
            break
        result = run_agent(prompt)
        print("Agent:", result["final_answer"])
        print("Trace:", json.dumps(result["trace"], indent=2))

