# 🥦 NutriBot — AI-Powered Nutrition Agent
### Built with Python Flask · IBM Watsonx.ai · Granite Models

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask)](https://flask.palletsprojects.com)
[![IBM Watsonx](https://img.shields.io/badge/IBM-Watsonx.ai-1F70C1?logo=ibm)](https://ibm.com/watsonx)

---

## 📋 Features

| Feature | Description |
|---------|-------------|
| 💬 **AI Chat** | Real-time nutrition Q&A powered by IBM Granite LLM |
| ⚖️ **BMI & TDEE** | Harris-Benedict BMR calculator with activity multiplier |
| 🍽️ **Meal Planner** | AI-generated daily/weekly meal plans with macros |
| 🔍 **Meal Analyzer** | Nutritional breakdown of any described meal |
| 👨‍👩‍👧 **Family Profiles** | Personalised plans for each family member |
| 🌙 **Dark Mode** | One-click dark/light theme toggle |
| 📱 **Mobile Ready** | Fully responsive Bootstrap 5 layout |
| 🇮🇳 **Indian Food Focus** | Curated Indian cuisine examples and Ayurveda tips |

---

## 🚀 Quick Start

### 1. Clone / Download the project

```bash
cd nutrition-agent
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your IBM Cloud credentials:

```env
IBM_API_KEY=your_actual_api_key
IBM_PROJECT_ID=your_actual_project_id
IBM_URL=https://us-south.ml.cloud.ibm.com
MODEL_ID=ibm/granite-13b-instruct-v2
FLASK_SECRET_KEY=your-random-secret-string
```

### 5. Run the application

```bash
python app.py
```

Open your browser at **http://localhost:5000** 🎉

---

## 🔑 Getting IBM Watsonx.ai Credentials

### Step 1 — IBM Cloud API Key
1. Go to [IBM Cloud Console](https://cloud.ibm.com)
2. Click your profile → **Manage → Access (IAM)**
3. Go to **API Keys** → **Create +**
4. Copy and save the key (shown only once!)

### Step 2 — Watsonx.ai Project ID
1. Go to [IBM Watsonx.ai](https://dataplatform.cloud.ibm.com/wx/home)
2. Click **Projects** → select or create a project
3. Go to project **Settings** → copy the **Project ID**

### Step 3 — Service URL
Use the URL matching your region:
| Region | URL |
|--------|-----|
| US South (Dallas) | `https://us-south.ml.cloud.ibm.com` |
| EU Germany | `https://eu-de.ml.cloud.ibm.com` |
| UK South | `https://eu-gb.ml.cloud.ibm.com` |
| AP Japan | `https://jp-tok.ml.cloud.ibm.com` |

---

## 🤖 Customising the Agent (AGENT_INSTRUCTIONS)

Open `app.py` and find the `AGENT_INSTRUCTIONS` block at the top:

```python
AGENT_INSTRUCTIONS = {
    "AGENT_NAME": "NutriBot",          # Change the bot's name
    "TONE": "friendly",                # formal | friendly | motivational | clinical
    "DIET_SPECIALIZATION": "indian",   # general | vegetarian | vegan | keto |
                                       # diabetic | heart-healthy | weight-loss |
                                       # indian | mediterranean
    "LANGUAGE_STYLE": "en",           # en | hinglish
    "INDIAN_FOOD_PREFS": True,        # True = prefer Indian food examples
    "CALORIE_UNITS": "kcal",          # kcal | kJ
    "SAFETY_RULES": [...],            # List of hard safety rules
    "SYSTEM_PROMPT_EXTRA": "...",     # Free-text added to the system prompt
}
```

### Examples

**Diabetic Specialist Bot (English, clinical):**
```python
AGENT_INSTRUCTIONS = {
    "AGENT_NAME": "DiabetesCoach",
    "TONE": "clinical",
    "DIET_SPECIALIZATION": "diabetic",
    "LANGUAGE_STYLE": "en",
    "INDIAN_FOOD_PREFS": True,
    "SYSTEM_PROMPT_EXTRA": "Focus on glycaemic index, HbA1c management, and portion control.",
}
```

**Kids Nutrition Bot (friendly, Hinglish):**
```python
AGENT_INSTRUCTIONS = {
    "AGENT_NAME": "BacchaNutri",
    "TONE": "friendly",
    "DIET_SPECIALIZATION": "general",
    "LANGUAGE_STYLE": "hinglish",
    "INDIAN_FOOD_PREFS": True,
    "SYSTEM_PROMPT_EXTRA": "Specialise in child nutrition (2–15 yrs). Use fun language and simple food names.",
}
```

---

## 📁 Project Structure

```
nutrition-agent/
├── app.py                  # Flask backend + AGENT_INSTRUCTIONS
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .env                    # Your actual credentials (git-ignored)
├── templates/
│   └── index.html          # Complete frontend (chat, BMI, meals, family)
└── README.md               # This file
```

---

## 🌐 Deployment

### Option A — Gunicorn (Linux/macOS production)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Option B — IBM Code Engine

```bash
# Build and push image
docker build -t nutribot .
docker tag nutribot icr.io/YOUR_NAMESPACE/nutribot:latest
docker push icr.io/YOUR_NAMESPACE/nutribot:latest

# Deploy
ibmcloud ce application create \
  --name nutribot \
  --image icr.io/YOUR_NAMESPACE/nutribot:latest \
  --env IBM_API_KEY=$IBM_API_KEY \
  --env IBM_PROJECT_ID=$IBM_PROJECT_ID
```

### Option C — Docker Compose

```yaml
# docker-compose.yml
version: '3.8'
services:
  nutribot:
    build: .
    ports:
      - "5000:5000"
    env_file:
      - .env
```

```bash
docker-compose up -d
```

### Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

### Option D — Railway / Render / Heroku

Set environment variables in the platform dashboard and deploy with:
```bash
git push heroku main   # or connect your GitHub repo
```

---

## 🔒 Security Notes

- **Never commit `.env`** — add it to `.gitignore`
- Use a strong random `FLASK_SECRET_KEY` in production
- Enable HTTPS in production (use a reverse proxy like Nginx)
- Consider rate-limiting `/api/chat` in production

---

## 🧪 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Chat with NutriBot |
| `POST` | `/api/bmi` | Calculate BMI + TDEE |
| `POST` | `/api/meal-plan` | Generate meal plan |
| `POST` | `/api/analyze-meal` | Analyse a meal |
| `POST` | `/api/family-nutrition` | Family nutrition plan |
| `GET`  | `/api/tips` | Daily nutrition tips |
| `GET`  | `/api/health` | Health check |

### Example — Chat Request

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me a high-protein Indian breakfast plan"}'
```

---

## 🤝 Contributing

Pull requests are welcome! For major changes, please open an issue first.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) file for details.

---

<div align="center">
  Made with ❤️ using <strong>IBM Watsonx.ai</strong> · Granite LLM
</div>
