# Beep task: support inbox automation

## Run it
1. Put `support_messages_200.csv` and `reply_policy.txt` next to `workflow.py`.
2. `export ANTHROPIC_API_KEY=...` (optional: `export MODEL=...`)
3. `python workflow.py classify` -> tags all messages, writes `classified.csv` and `usage_log.json`
4. `python workflow.py draft` -> drafts 10 replies, writes `output.csv` (message_id, intent, draft_reply)
5. `python workflow.py cost --in-price X --out-price Y` (USD per 1M tokens, from the model's pricing page)

Import `output.csv` into Google Sheets and set sharing to "anyone with the link can view".

## How it works
- Messages go to the model in batches of 20 with a prompt listing the 8 intents, short definitions and tie-break rules. Output is strict JSON.
- Code checks every id is returned and every label is one of the 8. One retry, then the batch is marked NEEDS_REVIEW (never a guessed label).
- 10 messages are picked in code (one per intent, then extras from the biggest intents). Replies are generated with the full policy text and checked for under 60 words.
- Real token counts from each API call are logged and used for the cost.

## Cost per 1,000 messages (estimate, not measured)
Model: claude-haiku-5-5, priced at $0.10 per 1M input tokens and $0.50 per 1M output tokens for prompts under 100K tokens (Anthropic's Haiku 5.5 pricing page, checked 9 Dec 2026).

Classification (batches of 20, so 50 API calls per 1,000 messages):
- Input: 50 calls x (about 550 prompt tokens + 20 messages x about 40 tokens) = about 67,500 tokens -> $0.0068
- Output: 1,000 x about 22 tokens (one id + intent in JSON) = about 22,000 tokens -> $0.0110
- Total: about $0.018 per 1,000 messages.

If a reply were drafted for every message: about 380 input + 70 output tokens each -> about $0.073 per 1,000. Classify + reply-all: about $0.09 per 1,000.

Token counts are my estimates from prompt length. Running `python workflow.py classify` logs real token counts and `python workflow.py cost --in-price 0.10 --out-price 0.50` recomputes this from them.

## What broke / limits
- The labels in `output.csv` were assigned by me (Claude) reading the 200 messages in a chat. They were not produced by running `workflow.py` against the API, which I had no key for. `workflow.py` is the rerunnable version of the same logic and has not been run on this data.
- Ambiguous cases: messages like "paisa kat gaya but course nahi khula" and "UPI se pay kiya, amount deducted, access nahi mila" (money debited, no access) are tagged payment_failed because the policy covers debited money. They could be course_access. "After certificate will companies call me" is tagged job_guarantee_question. "Why is the Data Analytics course so expensive" is tagged price_question.
- Messages about login loops, audio missing in a lesson, videos not loading and "where is my course" are judgement calls between login_issue and course_access.
- No ground-truth labels, so accuracy is unmeasured.
- The policy has no rule for login or course-access replies, so those drafts only ask for details (registered number, UPI transaction ID) and promise nothing.
- Draft replies were checked for the 60-word limit in code. No emojis and Hinglish matching were checked by reading.

https://docs.google.com/spreadsheets/d/1L8otHLSkxpVuEKz4pLCVr4giqlXN2X--1IFT5h5myoE/edit?gid=0#gid=0
