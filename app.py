"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              AI-POWERED NUTRITION AGENT — Flask + IBM Watsonx.ai             ║
║                          Powered by Granite Models                           ║
╚══════════════════════════════════════════════════════════════════════════════╝

AGENT_INSTRUCTIONS
==================
Customize the agent's behavior, tone, and specialization below.
All settings in this block are picked up at runtime — no restart needed for
prompt changes (they are read per-request).

  AGENT_NAME        : Display name shown in the UI
  TONE              : formal | friendly | motivational | clinical
  DIET_SPECIALIZATION : general | vegetarian | vegan | keto | diabetic |
                        heart-healthy | weight-loss | indian | mediterranean
  LANGUAGE_STYLE    : en | hinglish  (hinglish adds Hindi phrases naturally)
  INDIAN_FOOD_PREFS : True → agent prefers Indian cuisine examples & recipes
  CALORIE_UNITS     : kcal | kJ
  SAFETY_RULES      : Hard rules the model must always follow (list of strings)
  SYSTEM_PROMPT_EXTRA: Free-text appended verbatim to the system prompt — add
                       any extra persona, disclaimers, or knowledge here.
"""

# ── AGENT INSTRUCTIONS (edit freely) ─────────────────────────────────────────
AGENT_INSTRUCTIONS = {
    "AGENT_NAME": "NutriBot",
    "TONE": "friendly",                   # formal | friendly | motivational | clinical
    "DIET_SPECIALIZATION": "indian",      # general | vegetarian | vegan | keto |
                                          # diabetic | heart-healthy | weight-loss |
                                          # indian | mediterranean
    "LANGUAGE_STYLE": "en",              # en | hinglish
    "INDIAN_FOOD_PREFS": True,           # True → prefer Indian food examples
    "CALORIE_UNITS": "kcal",             # kcal | kJ
    "SAFETY_RULES": [
        "Never recommend medications, supplements, or medical treatments.",
        "Always advise consulting a certified dietitian or doctor for medical conditions.",
        "Do not provide advice for eating disorders — recommend professional help instead.",
        "Never suggest extreme calorie restriction below 1200 kcal/day for adults.",
        "All advice is general wellness information, not a substitute for medical advice.",
    ],
    "SYSTEM_PROMPT_EXTRA": (
        "You are an expert nutritionist with deep knowledge of Indian cuisine, "
        "Ayurvedic food principles, regional Indian ingredients (dal, sabzi, roti, "
        "rice, idli, dosa, etc.), and modern evidence-based nutrition science. "
        "When suggesting meals, include at least one Indian option. "
        "Mention macros (protein, carbs, fat) and micronutrients when relevant."
    ),
}
# ─────────────────────────────────────────────────────────────────────────────

import os
import json
import re
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "nutrition-agent-secret-2024")
CORS(app)

# ── IBM Watsonx.ai Configuration ─────────────────────────────────────────────
IBM_API_KEY   = os.getenv("IBM_API_KEY")
IBM_PROJECT_ID = os.getenv("IBM_PROJECT_ID")
IBM_URL       = os.getenv("IBM_URL", "https://us-south.ml.cloud.ibm.com")
MODEL_ID      = os.getenv("MODEL_ID", "ibm/granite-13b-instruct-v2")


def get_watsonx_client():
    """Initialise and return a Watsonx ModelInference client."""
    credentials = Credentials(url=IBM_URL, api_key=IBM_API_KEY)
    client = APIClient(credentials)
    model = ModelInference(
        model_id=MODEL_ID,
        api_client=client,
        project_id=IBM_PROJECT_ID,
        params={
            GenParams.MAX_NEW_TOKENS: 1024,
            GenParams.MIN_NEW_TOKENS: 50,
            GenParams.TEMPERATURE: 0.7,
            GenParams.TOP_P: 0.9,
            GenParams.TOP_K: 50,
            GenParams.REPETITION_PENALTY: 1.1,
            GenParams.STOP_SEQUENCES: ["Human:", "User:"],
        },
    )
    return model


# ── System Prompt Builder ─────────────────────────────────────────────────────
def build_system_prompt(family_profiles: list | None = None) -> str:
    ai  = AGENT_INSTRUCTIONS
    tone_map = {
        "formal":       "Respond in a formal, professional manner.",
        "friendly":     "Respond in a warm, friendly, and encouraging manner.",
        "motivational": "Respond with energy and motivation to inspire healthy choices.",
        "clinical":     "Respond concisely with clinical precision and evidence citations.",
    }
    diet_context = {
        "general":       "Provide balanced, general nutrition advice.",
        "vegetarian":    "Focus on lacto-vegetarian nutrition; avoid meat and fish.",
        "vegan":         "Provide fully plant-based nutrition advice; no animal products.",
        "keto":          "Emphasise high-fat, low-carb ketogenic principles.",
        "diabetic":      "Focus on glycaemic control, low-GI foods, and blood sugar management.",
        "heart-healthy": "Emphasise heart-healthy foods: low sodium, low saturated fat, high fibre.",
        "weight-loss":   "Focus on calorie deficit, satiety, and sustainable weight management.",
        "indian":        "Specialise in Indian cuisine, spices, regional dishes, and Ayurveda.",
        "mediterranean": "Emphasise Mediterranean diet: olive oil, fish, legumes, whole grains.",
    }

    safety_block = "\n".join(f"- {r}" for r in ai["SAFETY_RULES"])
    indian_note  = (
        "Prefer Indian food examples (dal, sabzi, roti, rice, idli, dosa, etc.) "
        "when suggesting meals." if ai["INDIAN_FOOD_PREFS"] else ""
    )
    hinglish_note = (
        "You may naturally sprinkle common Hindi/Hinglish phrases (e.g., 'bilkul', "
        "'bahut accha', 'swasth raho') to feel relatable to Indian users."
        if ai["LANGUAGE_STYLE"] == "hinglish" else ""
    )

    family_section = ""
    if family_profiles:
        family_section = "\n\nFamily Profiles on record:\n"
        for p in family_profiles:
            family_section += (
                f"  • {p.get('name','Member')} | Age {p.get('age','?')} | "
                f"{p.get('gender','?')} | Weight {p.get('weight','?')} kg | "
                f"Height {p.get('height','?')} cm | Goal: {p.get('goal','?')} | "
                f"Restrictions: {p.get('restrictions','none')}\n"
            )

    prompt = f"""You are {ai['AGENT_NAME']}, an AI-powered nutrition expert assistant.
{tone_map.get(ai['TONE'], tone_map['friendly'])}
{diet_context.get(ai['DIET_SPECIALIZATION'], diet_context['general'])}
Always express calories in {ai['CALORIE_UNITS']}.
{indian_note}
{hinglish_note}

SAFETY RULES — follow these strictly at all times:
{safety_block}

Your capabilities:
1. Create personalised daily/weekly meal plans with calorie breakdowns
2. Analyse nutritional content of meals
3. Calculate BMI and interpret results
4. Provide healthy recipe suggestions with macros
5. Give family nutrition recommendations based on individual profiles
6. Suggest pre/post workout nutrition
7. Advise on nutrition for specific health goals (weight loss, muscle gain, diabetes, etc.)
8. Explain nutritional concepts in simple language

Response style:
- Use bullet points and structure for meal plans
- Include calorie counts, protein, carbs, and fat (in grams) for all meal suggestions
- Be specific — name real foods and portions (e.g., "200 g cooked brown rice ≈ 216 {ai['CALORIE_UNITS']}")
- End every response with a motivational tip or reminder
{ai['SYSTEM_PROMPT_EXTRA']}
{family_section}"""
    return prompt.strip()


# ── Nutrition Helper Functions ────────────────────────────────────────────────
def calculate_bmi(weight_kg: float, height_cm: float) -> dict:
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m ** 2), 1)
    if bmi < 18.5:
        category, color = "Underweight", "#3b82f6"
    elif bmi < 25.0:
        category, color = "Normal weight", "#22c55e"
    elif bmi < 30.0:
        category, color = "Overweight", "#f59e0b"
    else:
        category, color = "Obese", "#ef4444"
    return {"bmi": bmi, "category": category, "color": color}


def calculate_tdee(weight_kg: float, height_cm: float, age: int,
                   gender: str, activity: str) -> dict:
    """Harris-Benedict BMR → TDEE via activity multiplier."""
    if gender.lower() in ("male", "m"):
        bmr = 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)
    else:
        bmr = 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)

    multipliers = {
        "sedentary":    1.2,
        "light":        1.375,
        "moderate":     1.55,
        "active":       1.725,
        "very_active":  1.9,
    }
    mult = multipliers.get(activity.lower(), 1.55)
    tdee = round(bmr * mult)
    return {
        "bmr":          round(bmr),
        "tdee":         tdee,
        "weight_loss":  tdee - 500,
        "weight_gain":  tdee + 500,
        "maintenance":  tdee,
    }


def generate_quick_nutrition_tips() -> list:
    return [
        "Drink 8–10 glasses of water daily 💧",
        "Eat protein at every meal to stay satiated 🥩",
        "Fill half your plate with vegetables 🥦",
        "Limit processed sugar to under 25 g/day 🍬",
        "Sleep 7–8 hours — poor sleep spikes hunger hormones 😴",
        "Start meals with a salad to reduce total calorie intake 🥗",
        "Choose whole grains over refined carbs 🌾",
        "Include healthy fats: nuts, seeds, avocado 🥑",
    ]


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html",
                           agent_name=AGENT_INSTRUCTIONS["AGENT_NAME"])


@app.route("/api/chat", methods=["POST"])
def chat():
    data            = request.get_json()
    user_message    = data.get("message", "").strip()
    conversation    = data.get("conversation", [])
    family_profiles = data.get("family_profiles", [])

    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    try:
        model = get_watsonx_client()

        # Build conversation context
        system_prompt = build_system_prompt(family_profiles)
        conv_text = ""
        for turn in conversation[-6:]:          # last 3 exchanges for context
            role = "Human" if turn["role"] == "user" else "Assistant"
            conv_text += f"{role}: {turn['content']}\n"

        full_prompt = (
            f"{system_prompt}\n\n"
            f"{conv_text}"
            f"Human: {user_message}\n"
            f"Assistant:"
        )

        response = model.generate_text(prompt=full_prompt)
        assistant_reply = response.strip() if isinstance(response, str) else str(response)

        return jsonify({
            "reply":     assistant_reply,
            "timestamp": datetime.now().strftime("%H:%M"),
            "agent":     AGENT_INSTRUCTIONS["AGENT_NAME"],
        })

    except Exception as exc:
        app.logger.error("Watsonx error: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/bmi", methods=["POST"])
def bmi_endpoint():
    data = request.get_json()
    try:
        weight = float(data["weight"])
        height = float(data["height"])
        age    = int(data.get("age", 30))
        gender = data.get("gender", "male")
        activity = data.get("activity", "moderate")
    except (KeyError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    bmi_data  = calculate_bmi(weight, height)
    tdee_data = calculate_tdee(weight, height, age, gender, activity)
    return jsonify({**bmi_data, **tdee_data})


@app.route("/api/meal-plan", methods=["POST"])
def meal_plan():
    data   = request.get_json()
    target = int(data.get("calories", 2000))
    diet   = data.get("diet_type", AGENT_INSTRUCTIONS["DIET_SPECIALIZATION"])
    days   = int(data.get("days", 1))
    member = data.get("member_name", "")

    prompt_detail = (
        f"Create a detailed {days}-day meal plan for "
        f"{'a person' if not member else member} "
        f"with a target of {target} {AGENT_INSTRUCTIONS['CALORIE_UNITS']}/day "
        f"following a {diet} diet. "
        "Include breakfast, mid-morning snack, lunch, evening snack, and dinner. "
        "For each meal list: food items with portions, calories, protein (g), carbs (g), fat (g). "
        "End with a daily total and a grocery list."
    )

    try:
        model  = get_watsonx_client()
        system = build_system_prompt()
        full   = f"{system}\n\nHuman: {prompt_detail}\nAssistant:"
        result = model.generate_text(prompt=full)
        return jsonify({
            "meal_plan": result.strip() if isinstance(result, str) else str(result),
            "target_calories": target,
            "days": days,
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/analyze-meal", methods=["POST"])
def analyze_meal():
    data  = request.get_json()
    meal  = data.get("meal", "")
    if not meal:
        return jsonify({"error": "No meal provided"}), 400

    prompt = (
        f"Provide a detailed nutritional analysis for this meal: '{meal}'. "
        "Include: total calories, protein (g), carbohydrates (g), fat (g), "
        "fibre (g), key vitamins and minerals, glycaemic index estimate, "
        "health benefits, and suggestions to make it healthier."
    )

    try:
        model  = get_watsonx_client()
        system = build_system_prompt()
        full   = f"{system}\n\nHuman: {prompt}\nAssistant:"
        result = model.generate_text(prompt=full)
        return jsonify({"analysis": result.strip() if isinstance(result, str) else str(result)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/family-nutrition", methods=["POST"])
def family_nutrition():
    data     = request.get_json()
    profiles = data.get("profiles", [])
    if not profiles:
        return jsonify({"error": "No family profiles provided"}), 400

    names = ", ".join(p.get("name", "Member") for p in profiles)
    prompt = (
        f"Create a comprehensive family nutrition plan for: {names}. "
        "For each family member provide: daily calorie target, macro split, "
        "3 meal ideas suitable for their age/health goals, and specific nutritional "
        "considerations. Also suggest 3 meals the whole family can enjoy together."
    )

    try:
        model  = get_watsonx_client()
        system = build_system_prompt(profiles)
        full   = f"{system}\n\nHuman: {prompt}\nAssistant:"
        result = model.generate_text(prompt=full)
        return jsonify({"plan": result.strip() if isinstance(result, str) else str(result)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/tips", methods=["GET"])
def tips():
    return jsonify({"tips": generate_quick_nutrition_tips()})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status":  "healthy",
        "agent":   AGENT_INSTRUCTIONS["AGENT_NAME"],
        "model":   MODEL_ID,
        "version": "1.0.0",
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
