import csv
codes = ("XJXSCLSXSP"+"LRCLSRPPLX"+"XJRXXCXSSP"+"ALJXXXLCLR"+"LASSLJXRCJ"+"SLPRPJCSRR"+"AXCSXJJRXS"+"PXLSXCXLSP"+"SJSCPCXXAL"+"AJCSASRRCL"
         +"SXCCSLRXCS"+"CRARJRPCRC"+"RCJXCRRCXR"+"JXPXXSPXXR"+"LLXASJAXLA"+"SPAXXCPSJP"+"RRJLLPRJCR"+"LSLPLJASSS"+"SJJJALRLAA"+"JASSPCXPSJ")
names = {"P":"payment_failed","R":"refund_request","C":"certificate_not_received","L":"login_issue",
         "A":"course_access","X":"price_question","J":"job_guarantee_question","S":"stop_messages"}
assert len(codes) == 200
drafts = {
 "M018": "Sorry for the trouble. If money was debited, it is auto-reversed within 5-7 working days. Please share your UPI transaction ID so we can check. We cannot promise an instant refund, but we will track this for you.",
 "M012": "Aapne 3 din pehle course liya hai, yaani aap 7 din ke andar hain. Agar course ka 30% se kam dekha hai to full refund milta hai. Isse zyada dekha ho to refund nahi hota, lekin hum course switch offer kar sakte hain.",
 "M114": "Sorry the course was not useful for you. You get a full refund within 7 days of purchase if you have watched less than 30% of the course. Otherwise we cannot refund, but we can offer a course switch. Please share your purchase date.",
 "M005": "Badhai ho test pass karne ki. Certificate final test pass karne ke 24 ghante ke andar issue ho jata hai. Agar 24 ghante se zyada ho gaye hain aur nahi mila, to apna registered number bhejiye. Naam sahi karwana ho to 48 ghante lagte hain.",
 "M006": "Maaf kijiye, OTP mein dikkat ho rahi hai. Kripya apna registered phone number aur kaunsa phone use kar rahe hain batayein, hum check karenge. Kuch der baad OTP dobara try kar sakte hain.",
 "M061": "Sorry about this. Please share your registered phone number and the UPI transaction ID of your payment so we can check and unlock your module. Thank you for your patience.",
 "M003": "Abhi koi discount code ya student discount available nahi hai. Ek course ki fees Rs 249 hai, aur Data Analytics Pro Rs 1,499 ka hai. Dhanyavaad.",
 "M024": "Abhi EMI option available nahi hai. Data Analytics Pro Rs 1,499 ka hai aur abhi koi discount code bhi nahi hai. Dhanyavaad.",
 "M002": "We cannot promise a job or placement. The course gives you practical skills, practice, and a certificate on completion, which can support your job search. Please let us know if you want details about any course.",
 "M004": "Aap unsubscribe ho gaye hain.",
}
for k, v in drafts.items():
    assert len(v.split()) < 60, k
with open("output.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["message_id", "intent", "draft_reply"])
    for i, c in enumerate(codes, 1):
        mid = f"M{i:03d}"; w.writerow([mid, names[c], drafts.get(mid, "")])
from collections import Counter
print(Counter(names[c] for c in codes))
