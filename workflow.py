"""Beep task: tag support messages into 8 intents, draft 10 policy replies, report cost.

Usage:
  export ANTHROPIC_API_KEY=...
  python workflow.py classify   # -> classified.csv, usage_log.json
  python workflow.py draft      # -> output.csv (message_id,intent,draft_reply)
  python workflow.py cost --in-price 1.00 --out-price 5.00   # USD per 1M tokens, from the pricing page
"""
import csv, json, os, sys, time, argparse, urllib.request
from collections import Counter

MODEL = os.environ.get("MODEL", "claude-haiku-5-5")
INTENTS = ["payment_failed", "refund_request", "certificate_not_received", "login_issue",
           "course_access", "price_question", "job_guarantee_question", "stop_messages"]
BATCH = 20
POLICY = open("reply_policy.txt", encoding="utf-8").read()

CLASSIFY_SYSTEM = f"""You tag WhatsApp support messages (Hinglish or English) from students of an online course company.
Give each message EXACTLY ONE intent from this list, never any other label:
- payment_failed: payment did not go through, or money was debited but the course was not activated
- refund_request: wants money back, cancellation with refund, asks about refund status
- certificate_not_received: certificate missing, delayed, or has a wrong name
- login_issue: cannot log in, OTP not coming, password problems, account locked
- course_access: paid but cannot open the course, content/videos not showing, access or enrolment problems after login works
- price_question: asks about fees, discounts, coupon codes, EMI
- job_guarantee_question: asks about job, placement, internship, salary guarantee
- stop_messages: wants to unsubscribe or stop messages (STOP, band karo, mat bhejo)
Tie-breaks: if money was debited and the issue is the payment itself -> payment_failed. If the person explicitly asks for money back -> refund_request. If they can log in but cannot see the course -> course_access. If they cannot log in -> login_issue.
Return ONLY a JSON array like [{{"message_id":"...","intent":"..."}}] with one object per input message, same ids, no extra text."""

DRAFT_SYSTEM = f"""You write WhatsApp support replies for Pehla Kadam following this policy exactly.

{POLICY}

Output ONLY the reply text. Under 60 words. Polite. No emojis. Hinglish if the customer wrote Hinglish, else English.
Never promise a job, placement, internship, discount, EMI or an instant refund."""

def call(system, user, max_tokens=2000):
    body = json.dumps({"model": MODEL, "max_tokens": max_tokens, "system": system,
                       "messages": [{"role": "user", "content": user}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
        "content-type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            return d["content"][0]["text"], d["usage"]["input_tokens"], d["usage"]["output_tokens"]
        except Exception as e:
            print("API error, retrying:", e); time.sleep(2 * (attempt + 1))
    raise RuntimeError("API failed 3 times")

def load_messages():
    with open("support_messages_200.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0].keys())
    id_col = next((c for c in cols if "id" in c.lower()), cols[0])
    text_col = next((c for c in cols if c.lower() in ("message", "text", "body", "message_text")),
                    next(c for c in cols if c != id_col))
    return [(r[id_col], r[text_col]) for r in rows]

def log_usage(kind, i, o):
    p = "usage_log.json"
    log = json.load(open(p)) if os.path.exists(p) else []
    log.append({"kind": kind, "input_tokens": i, "output_tokens": o}); json.dump(log, open(p, "w"))

def classify():
    msgs = load_messages(); result = {}; review = []
    if os.path.exists("usage_log.json"): os.remove("usage_log.json")
    for s in range(0, len(msgs), BATCH):
        chunk = msgs[s:s + BATCH]; ids = {m[0] for m in chunk}
        payload = json.dumps([{"message_id": m[0], "message": m[1]} for m in chunk], ensure_ascii=False)
        for attempt in range(2):
            text, i, o = call(CLASSIFY_SYSTEM, payload); log_usage("classify", i, o)
            try:
                arr = json.loads(text[text.index("["): text.rindex("]") + 1])
                got = {str(a["message_id"]): a["intent"] for a in arr}
                if set(got) == {str(x) for x in ids} and all(v in INTENTS for v in got.values()):
                    result.update(got); break
            except Exception: pass
        else:
            review += [m[0] for m in chunk]
        print(f"done {min(s + BATCH, len(msgs))}/{len(msgs)}")
    with open("classified.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["message_id", "intent", "message"])
        for mid, t in msgs: w.writerow([mid, result.get(str(mid), "NEEDS_REVIEW"), t])
    print(Counter(result.values())); print("needs review:", review)

def pick_ten(rows):
    by = {k: [r for r in rows if r["intent"] == k] for k in INTENTS}
    chosen = [by[k][0] for k in INTENTS if by[k]]
    extra = sorted(INTENTS, key=lambda k: -len(by[k]))
    for k in extra:
        if len(chosen) >= 10: break
        for r in by[k]:
            if r not in chosen: chosen.append(r); break
    return chosen[:10]

def draft():
    rows = list(csv.DictReader(open("classified.csv", encoding="utf-8")))
    replies = {}
    for r in pick_ten(rows):
        for attempt in range(3):
            text, i, o = call(DRAFT_SYSTEM, f"Customer message: {r['message']}", 300); log_usage("draft", i, o)
            text = text.strip()
            if len(text.split()) < 60: break
        replies[r["message_id"]] = text
    with open("output.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["message_id", "intent", "draft_reply"])
        for r in rows: w.writerow([r["message_id"], r["intent"], replies.get(r["message_id"], "")])
    print("drafted", len(replies), "replies")

def cost(a):
    log = json.load(open("usage_log.json")); n = len(load_messages())
    c = [x for x in log if x["kind"] == "classify"]; d = [x for x in log if x["kind"] == "draft"]
    cin, cout = sum(x["input_tokens"] for x in c), sum(x["output_tokens"] for x in c)
    classify_usd = (cin * a.in_price + cout * a.out_price) / 1e6
    per1k = classify_usd / n * 1000
    print(f"Classify: {cin} in / {cout} out tokens for {n} messages = ${classify_usd:.4f} -> ${per1k:.3f} per 1,000 messages")
    if d:
        din, dout = sum(x["input_tokens"] for x in d), sum(x["output_tokens"] for x in d)
        per_reply = (din * a.in_price + dout * a.out_price) / 1e6 / len(d)
        print(f"Draft: ${per_reply:.5f} per reply -> ${per_reply * 1000:.3f} per 1,000 if every message got a reply")
        print(f"Classify + reply-all: ${per1k + per_reply * 1000:.3f} per 1,000 messages")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["classify", "draft", "cost"])
    p.add_argument("--in-price", type=float); p.add_argument("--out-price", type=float)
    a = p.parse_args()
    {"classify": classify, "draft": draft, "cost": lambda: cost(a)}[a.cmd]()
