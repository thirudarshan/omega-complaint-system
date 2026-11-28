from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

DATA_PATH = Path(__file__).parent / "data" / "complaints.csv"

class ComplaintClassifier:
    def __init__(self):
        data = pd.read_csv(DATA_PATH)
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True, strip_accents="unicode")),
            ("model", LogisticRegression(max_iter=1000, class_weight="balanced"))
        ])
        self.pipeline.fit(data["complaint"], data["category"])

    def predict(self, text):
        probabilities = self.pipeline.predict_proba([text])[0]
        classes = self.pipeline.named_steps["model"].classes_
        best_index = probabilities.argmax()
        return str(classes[best_index]), float(probabilities[best_index])

    def predict_priority(self, text):
        # Transparent keyword baseline for the hackathon prototype.
        # In production, priority should be reviewed by staff and trained/evaluated separately.
        text = text.lower()
        urgent_terms = [
            "fire", "smoke", "electric shock", "exposed wire", "short circuit",
            "no drinking water", "unsafe", "accident", "harassment", "threat",
            "collapsed", "emergency", "gas leak"
        ]
        high_terms = ["no water", "not working", "broken", "severe", "urgent", "injury"]
        if any(term in text for term in urgent_terms):
            return "High"
        if any(term in text for term in high_terms):
            return "Medium"
        return "Low"
