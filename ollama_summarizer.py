
import requests


def summarize_incident(text, model="qwen2.5-1.5b-instruct:2"):

    url = "http://localhost:1234/v1/chat/completions"

    if not text or not text.strip():
        print("[ERROR] Incident text is empty!")
        return None

    prompt = f"""
You are an expert IT Major Incident Manager working in an enterprise IT environment.

Your task is to create a concise and accurate summary of the complete incident information provided below.

STRICT INSTRUCTIONS:

1. Write exactly one concise paragraph of approximately 50-75 words.
2. Use 3-4 clear, professional sentences.
3. Explain the main issue and its business impact.
4. Include only 2-3 important developments from the updates.
5. Clearly explain the current situation or final outcome.
6. If resolved, explicitly mention that the incident is resolved.
7. If unresolved, explain what remains unavailable and whether restoration is pending.
8. Do not include the incident number, priority, or service name as headings.
9. Do not include timestamps, contact details, headings, bullet points, or numbered lists.
10. Avoid repetition and unnecessary technical details.
11. Never invent information or make unsupported assumptions.
12. Return only the summary paragraph.

INCIDENT DETAILS:

{text}
"""

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a professional IT Major Incident Management assistant. Produce accurate, concise incident summaries."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2,
        "max_tokens": 180,
        "stream": False
    }

    try:
        print("[AI] Connecting to LM Studio...")
        print("[AI] Model:", model)
        print("[AI] Input length:", len(text))

        response = requests.post(
            url,
            json=payload,
            timeout=180
        )

        print("[AI] HTTP Status:", response.status_code)

        response.raise_for_status()

        data = response.json()

        summary = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )

        if summary:
            print("[AI] Qwen summary generated successfully!")
            return summary

        print("[ERROR] Qwen returned an empty response.")
        print("Full response:", data)

        return None

    except requests.exceptions.ConnectionError:
        print("[ERROR] Cannot connect to LM Studio.")
        print("[ERROR] Make sure LM Studio's local server is running.")
        return None

    except requests.exceptions.Timeout:
        print("[ERROR] Qwen request timed out.")
        return None

    except Exception as e:
        print("[ERROR]", type(e).__name__, str(e))
        return None
