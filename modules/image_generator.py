import base64, requests
from config import settings as S

STYLES = ["Professional advertisement", "Realistic", "Cinematic", "3D", "Infographic"]

def generate_image(prompt):
    if not S.GEMINI_KEY:
        raise RuntimeError("No image was generated. Add GEMINI_API_KEY to the .env file.")
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{S.IMAGE_MODEL}:generateContent",
                      headers={"x-goog-api-key": S.GEMINI_KEY},
                      json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=180)
    if not r.ok:
        raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:300]}")
    for cand in r.json().get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            if "inlineData" in part:
                return base64.b64decode(part["inlineData"]["data"]), part["inlineData"]["mimeType"]
    raise RuntimeError("Gemini returned no image.")
