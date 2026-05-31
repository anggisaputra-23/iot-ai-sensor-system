import sys
import json
import os
import re
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "scaler.pkl")
LABEL_ENCODER_PATH = os.path.join(BASE_DIR, "label_encoder.pkl")

FEATURE_COLUMNS = [
    "temperature",
    "humidity",
    "co",
    "lpg",
    "smoke",
    "light_intensity",
    "motion_status"
]


def parse_input_json(raw_input):
    cleaned_input = raw_input.strip()

    if (cleaned_input.startswith("'") and cleaned_input.endswith("'")) or (
        cleaned_input.startswith('"') and cleaned_input.endswith('"')
    ):
        cleaned_input = cleaned_input[1:-1]

    try:
        return json.loads(cleaned_input)
    except json.JSONDecodeError:
        normalized_input = re.sub(
            r'([\{,\s])([A-Za-z_][A-Za-z0-9_]*)\s*:',
            r'\1"\2":',
            cleaned_input,
        )
        return json.loads(normalized_input)

def main():
    try:
        if len(sys.argv) < 2:
            raise ValueError("Input JSON tidak ditemukan.")

        input_json = " ".join(sys.argv[1:]).strip()
        data = parse_input_json(input_json)

        input_data = pd.DataFrame([{
            "temperature": float(data["temperature"]),
            "humidity": float(data["humidity"]),
            "co": float(data["co"]),
            "lpg": float(data["lpg"]),
            "smoke": float(data["smoke"]),
            "light_intensity": float(data["light_intensity"]),
            "motion_status": int(data["motion_status"])
        }], columns=FEATURE_COLUMNS)

        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        label_encoder = joblib.load(LABEL_ENCODER_PATH)

        input_scaled = scaler.transform(input_data)

        prediction_code = model.predict(input_scaled)[0]
        prediction_proba = model.predict_proba(input_scaled)[0]

        prediction_label = label_encoder.inverse_transform([prediction_code])[0]
        prediction_score = float(max(prediction_proba))

        result = {
            "status": "success",
            "prediction_label": prediction_label,
            "prediction_score": round(prediction_score, 4),
            "prediction_code": int(prediction_code)
        }

        print(json.dumps(result))

    except Exception as e:
        result = {
            "status": "error",
            "message": str(e)
        }

        print(json.dumps(result))


if __name__ == "__main__":
    main()