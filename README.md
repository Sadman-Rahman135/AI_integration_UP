# Task & Notes Agent

Small command-line agent for the AI agent assignment. Gemini decides whether to call a tool (`add_task` or `list_tasks`), the code runs it and sends the result back, and it prints a final answer with a JSON trace of the steps.

## Run

```
pip install -r requirements.txt
$env:GEMINI_API_KEY="your-key"    # or put GEMINI_API_KEY=your-key in a .env file
python agent.py                   # uses Gemini
python agent.py --mock            # offline mock, no key needed
```

## Sample (mock mode)

```
You: Remind me to review the PR at 4 PM and list my current tasks
Agent: Saved task: 'Remind me to review the PR at 4 PM'
1. Remind me to review the PR at 4 PM
Trace: [
  {"step": 1, "type": "tool_call", "tool": "add_task", "args": {"title": "Remind me to review the PR at 4 PM"}, "result": "Saved task: 'Remind me to review the PR at 4 PM'"},
  {"step": 1, "type": "tool_call", "tool": "list_tasks", "args": {}, "result": "1. Remind me to review the PR at 4 PM"},
  {"step": 2, "type": "final_answer", "text": "Saved task: 'Remind me to review the PR at 4 PM'\n1. Remind me to review the PR at 4 PM"}
]
```

## Notes

- The agent loop stops after 4 steps (`MAX_STEPS`), so it can't run forever.
- Empty prompts, empty task titles, unknown tools and API errors return a message instead of crashing.
- Tasks are kept in memory and reset when you quit.
- Uses `gemini-3.5-flash-lite` with temperature 0.
- I used Claude as a chat assistant for explanations, debugging and some code snippets, which the assignment allows.