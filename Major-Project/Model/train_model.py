
from pathlib import Path

import joblib
from datasets import load_from_disk
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = BASE_DIR / "Dataset" / "air_dialogue"
MODEL_PATH = BASE_DIR / "Model" / "chatbot_model.pkl"


def prepare_data():
    dataset = load_from_disk(str(DATASET_PATH))

    texts = []
    labels = []

    for row in dataset:
        customer_messages = [
            message.split(":", 1)[1].strip()
            for message in row["dialogue"]
            if message.lower().startswith("customer:")
            and len(message.split(":", 1)[1].split()) >= 5
        ]

        if not customer_messages:
            continue

        # Longest customer message is generally the main request.
        main_message = max(customer_messages, key=len)
        goal = row["intent"]["goal"]

        texts.append(main_message)
        labels.append(goal)

    return texts, labels


def train_model():
    texts, labels = prepare_data()

    X_train, X_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.20,
        random_state=42,
        stratify=labels
    )

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            max_features=20000,
            ngram_range=(1, 2)
        )),
        ("classifier", LogisticRegression(
            max_iter=1000
        ))
    ])

    print("Training model...")
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    print("\nModel Evaluation")
    print("Total samples:", len(texts))
    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))
    print("Accuracy:", round(accuracy_score(y_test, predictions) * 100, 2), "%")
    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    joblib.dump(model, MODEL_PATH)

    print("\nModel training completed.")
    print("Saved model:", MODEL_PATH)


if __name__ == "__main__":
    train_model()
