
from pathlib import Path

import joblib
from flask import Flask, request, jsonify
from flask_cors import CORS


app = Flask(__name__)
CORS(app)

# Load trained ML model
BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE_DIR / "Model" / "chatbot_model.pkl"

model = joblib.load(MODEL_PATH)

# Store conversations temporarily
conversations = {}

# Minimum confidence for accepting a prediction
CONFIDENCE_THRESHOLD = 0.55


# Predict intent using trained ML model
def detect_intent(message):
    probabilities = model.predict_proba([message])[0]

    best_index = probabilities.argmax()
    confidence = float(probabilities[best_index])
    intent = str(model.classes_[best_index])

    if confidence < CONFIDENCE_THRESHOLD:
        return "unknown", confidence

    return intent, confidence


# Questions for each request
questions = {
    "book": {
        "departure": "Which city are you departing from?",
        "destination": "Where would you like to go?",
        "date": "What is your travel date?",
        "passengers": "How many passengers will travel?"
    },
    "cancel": {
        "booking_reference": "Please provide your booking reference."
    },
    "change": {
        "booking_reference": "Please provide your booking reference.",
        "new_date": "What is your new travel date?"
    }
}


# Check backend status
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "message": "Chatbot API is running",
        "model_loaded": True
    })


# Test ML prediction
@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "Please enter a message"}), 400

    intent, confidence = detect_intent(message)

    return jsonify({
        "message": message,
        "intent": intent,
        "confidence": round(confidence, 4)
    })


# Main chatbot
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    message = data.get("message", "").strip()
    conversation_id = data.get("conversation_id", "default")

    if not message:
        return jsonify({"reply": "Please enter your request."}), 400

    if conversation_id not in conversations:
        conversations[conversation_id] = {
            "intent": None,
            "step": None,
            "details": {}
        }

    conversation = conversations[conversation_id]
    completed = False

    # Identify intent using ML model
    if conversation["intent"] is None:

        intent, confidence = detect_intent(message)

        if intent == "unknown":
            reply = (
                "I can help with flight booking, cancellation, "
                "or changing a booking. What would you like to do?"
            )

        else:
            conversation["intent"] = intent
            conversation["details"] = {}

            if intent == "book":
                conversation["step"] = "departure"
            else:
                conversation["step"] = "booking_reference"

            reply = questions[intent][conversation["step"]]

    else:
        # Save user's answer
        current_step = conversation["step"]
        conversation["details"][current_step] = message

        intent = conversation["intent"]

        if intent == "book":
            steps = ["departure", "destination", "date", "passengers"]
        elif intent == "cancel":
            steps = ["booking_reference"]
        else:
            steps = ["booking_reference", "new_date"]

        current_index = steps.index(current_step)

        if current_index + 1 < len(steps):
            next_step = steps[current_index + 1]
            conversation["step"] = next_step
            reply = questions[intent][next_step]

        else:
            details = conversation["details"]

            if intent == "book":
                reply = (
                    "Your flight request has been prepared!\n\n"
                    f"Departure: {details['departure']}\n"
                    f"Destination: {details['destination']}\n"
                    f"Travel Date: {details['date']}\n"
                    f"Passengers: {details['passengers']}\n\n"
                    "This is a prototype. No actual ticket has been booked."
                )

            elif intent == "cancel":
                reply = (
                    "Your cancellation request has been prepared.\n\n"
                    f"Booking Reference: {details['booking_reference']}\n\n"
                    "No actual flight has been cancelled."
                )

            else:
                reply = (
                    "Your flight change request has been prepared.\n\n"
                    f"Booking Reference: {details['booking_reference']}\n"
                    f"New Travel Date: {details['new_date']}\n\n"
                    "No actual flight has been changed."
                )

            # Reset conversation after completion
            conversation["intent"] = None
            conversation["step"] = None
            conversation["details"] = {}
            completed = True

    return jsonify({
        "reply": reply,
        "intent": conversation["intent"],
        "complete": completed
    })


if __name__ == "__main__":
    app.run(debug=True)
