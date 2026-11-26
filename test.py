from google import genai

client = genai.Client(api_key="AIzaSyCrs8rcucG2LUcdSjkLTXVNjMhPJZtcufc")

client.models.generate_content(
    model="gemini-2.5-flash",
    contents="hello"
)