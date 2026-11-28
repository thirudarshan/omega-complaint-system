# Smart Campus – OMEGA (PS18)

A beginner-friendly hackathon prototype for an AI-powered Student Complaint Classification System.

## Features
- Student complaint submission
- TF-IDF + Logistic Regression category prediction
- Rule-based priority suggestion
- Unique ticket ID
- Student ticket tracking
- Admin dashboard, category filters and status updates
- SQLite local database

## Requirements
- Python 3.10 or newer
- Internet connection for the first installation only

## Setup (Windows)
1. Extract the ZIP file.
2. Open the extracted `omega_complaint_system` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

5. Activate it:

   ```bash
   .venv\Scripts\activate
   ```

6. Install packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

7. Start the app:

   ```bash
   streamlit run app.py
   ```

8. The app opens in your browser, normally at `http://localhost:8501`.

## Setup (macOS / Linux)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## Demo walkthrough
1. Open **Submit Complaint**.
2. Enter a student name and a complaint such as: "The projector in classroom 204 is broken."
3. Submit and note the generated ticket ID.
4. Open **Track Complaint** and enter the ticket ID.
5. Open **Admin Dashboard** and enter the demo password `omega123`.
6. Change the complaint status to `In Progress` or `Resolved`.
7. Track the ticket again to show the updated status.

## Project structure
```text
omega_complaint_system/
├── app.py
├── classifier.py
├── database.py
├── requirements.txt
├── README.md
└── data/
    └── complaints.csv
```

## Important limitations (explain honestly to judges)
- The included CSV is a small demonstration dataset. It is not enough for reliable real-world deployment.
- The model predicts one of four broad categories: Academics, Hostel, Transportation, Infrastructure, Other.
- Priority is a transparent keyword-based suggestion, not a separately trained AI model.
- Confidence is a model probability, not a guarantee of correctness.
- The admin password is hard-coded for a local demo only. Replace it with proper authentication before real deployment.
- SQLite is suitable for a local prototype; a deployed multi-user system should use a managed database and secure access controls.
- Do not enter real sensitive student information into the public demo.

## Improving the model
Collect a larger, balanced dataset with real or carefully reviewed synthetic examples for every category. Split it into train/test sets, measure precision, recall and F1-score, inspect confusion matrices, and add a human correction workflow. Add a `subcategory` field only after the five required categories work reliably.
