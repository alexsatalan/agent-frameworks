# CrewAI + Vertex AI Setup Playbook

Acest playbook descrie pașii standard pentru a crea și rula un proiect nou CrewAI folosind Vertex AI în medii unde Gemini Developer API (`generativelanguage.googleapis.com`) este blocat.

## 0. Creează proiectul

```bash
crewai create crew my_project
cd my_project
```

---

## 1. Activează virtual environment-ul proiectului

```bash
source .venv/bin/activate
```

Verifică:

```bash
which python
```

Rezultatul trebuie să fie ceva de forma:

```text
.../my_project/.venv/bin/python
```

Nu trebuie să indice către venv-ul altui proiect.

---

## 2. Instalează LiteLLM împreună cu dependențele Google

În loc de:

```bash
uv add litellm
```

folosește:

```bash
uv add "litellm[google]"
```

Acesta instalează inclusiv:

- litellm
- google-auth
- google-cloud-aiplatform
- dependențele necesare pentru Vertex AI

---

## 3. Configurează ADC (Application Default Credentials)

O singură dată pe mașină:

```bash
gcloud auth application-default login
```

Verificare:

```bash
gcloud auth application-default print-access-token
```

Dacă primești un token, ADC funcționează.

---

## 4. Creează fișierul .env

```env
GOOGLE_CLOUD_PROJECT=my-project
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_GENAI_USE_VERTEXAI=True
```

Evită:

```env
GOOGLE_API_KEY=...
GEMINI_API_KEY=...
```

în medii unde endpointul Gemini Developer API este blocat.

---

## 5. Testează LiteLLM înainte de CrewAI

```bash
python -c "
from litellm import completion

response = completion(
    model='vertex_ai/gemini-2.5-flash',
    messages=[
        {'role':'user','content':'hello'}
    ]
)

print(response.choices[0].message.content)
"
```

Dacă acest test merge, Vertex AI este configurat corect.

---

## 6. Configurează agents.yaml

Folosește:

```yaml
llm: vertex_ai/gemini-2.5-flash
```

Nu:

```yaml
llm: gemini/gemini-2.5-flash
```

pentru că acesta folosește Gemini Developer API.

---

## 7. Rulează CrewAI

```bash
crewai run
```

---

# Troubleshooting

## Eroare: No module named google.auth

Instalează:

```bash
uv add "litellm[google]"
```

sau:

```bash
uv add google-cloud-aiplatform
```

---

## Eroare: TLS handshake timeout / Bad file descriptor

Dacă vezi referințe către:

```text
generativelanguage.googleapis.com
```

înseamnă că aplicația încearcă să folosească Gemini Developer API.

Verifică:

```yaml
llm: vertex_ai/gemini-2.5-flash
```

și elimină:

```env
GOOGLE_API_KEY
GEMINI_API_KEY
```

---

## Warning: VIRTUAL_ENV does not match project environment

Dezactivează venv-ul curent:

```bash
deactivate
```

Apoi activează venv-ul proiectului:

```bash
source .venv/bin/activate
```

Verifică din nou:

```bash
which python
```

---

# Checklist rapid pentru proiecte noi

```bash
crewai create crew my_project
cd my_project

source .venv/bin/activate

uv add "litellm[google]"

gcloud auth application-default login
```

`.env`

```env
GOOGLE_CLOUD_PROJECT=my-project
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_GENAI_USE_VERTEXAI=True
```

`agents.yaml`

```yaml
llm: vertex_ai/gemini-2.5-flash
```

Test:

```bash
python -c "
from litellm import completion

print(
    completion(
        model='vertex_ai/gemini-2.5-flash',
        messages=[{'role':'user','content':'hello'}]
    ).choices[0].message.content
)
"
```

Dacă testul funcționează:

```bash
crewai run
```
