# 🤖 HireIQ — AI-Powered Resume Screening & Hiring System

A production-grade, fully automated hiring pipeline that uses three classical algorithms to screen, rank, and schedule interviews for candidates.

---

## 🎯 Algorithms

| Algorithm | Purpose | Complexity |
|-----------|---------|------------|
| **Longest Common Subsequence (LCS)** | Compute similarity between resume text and job description → Match Score % | O(m×n) |
| **Fractional Knapsack (Greedy)** | Select top-N candidates by composite score (LCS + experience + CGPA) | O(n log n) |
| **Activity Selection (Greedy)** | Assign non-overlapping interview slots to selected candidates | O(n log n) |

---

## 📁 Project Structure

```
resume-screening/
├── backend/
│   ├── app.py                    # Flask entry point
│   ├── requirements.txt
│   ├── algorithms/
│   │   ├── lcs.py               # LCS similarity algorithm
│   │   ├── knapsack.py          # Fractional Knapsack selection
│   │   └── activity_selection.py # Interview scheduling
│   ├── services/
│   │   ├── resume_parser.py     # PDF/text extraction & parsing
│   │   └── pipeline.py          # Orchestration pipeline
│   ├── routes/
│   │   ├── upload.py            # POST /api/upload
│   │   ├── candidates.py        # GET /api/candidates, /export
│   │   ├── analysis.py          # GET /api/sessions
│   │   └── interviews.py        # GET /api/interviews
│   └── database/
│       └── db.py                # SQLite schema & init
├── frontend/
│   └── index.html               # Complete React SPA (no build step)
└── README.md
```

---

## ⚡ Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the API server
python app.py
```

The backend runs at **http://localhost:5000**

### 2. Frontend Setup

No build step required! Open the HTML file directly:

```bash
# Option A: Open in browser directly
open frontend/index.html

# Option B: Serve with Python (recommended — avoids CORS with some browsers)
cd frontend
python -m http.server 3000
# Then visit http://localhost:3000
```

---

## 🔗 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload` | Upload resumes + JD, runs full pipeline |
| `GET`  | `/api/candidates?session_id=N` | List ranked candidates |
| `GET`  | `/api/candidates/export?session_id=N` | Download CSV |
| `GET`  | `/api/interviews?session_id=N` | List scheduled interviews |
| `GET`  | `/api/sessions` | List all analysis sessions |
| `GET`  | `/api/health` | Health check |

### POST /api/upload — Form Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `files[]` | File | ✓ | Resume files (.pdf or .txt), multiple |
| `job_description` | string | ✓ | Full JD text |
| `job_title` | string | | Role title |
| `top_n` | int | | Candidates to select (default: 5) |

---

## 🧠 Algorithm Details

### 1. LCS (Longest Common Subsequence)
```
Input  : resume_text (string), job_description (string)
Process: Tokenise → build DP table → backtrack for matched tokens
Output : { score: float (0-100%), matched_keywords: list }
```

### 2. Fractional Knapsack
```
Input  : candidates[], top_n (capacity)
Process: composite_score = 0.55×LCS + 0.30×exp_norm + 0.15×cgpa_norm
         Sort by composite score, greedy fill until capacity
Output : ranked candidates with selected=True/False
```

### 3. Activity Selection
```
Input  : selected_candidates[]
Process: Generate M interview slots → sort by finish time
         Greedily pick non-overlapping slots
Output : interview schedule with date, start, end, interviewer
```

---

## 📦 requirements.txt

```
flask==3.0.3
flask-cors==4.0.1
PyPDF2==3.0.1
pdfminer.six==20221105
```

---

## 🗄 Database Schema (SQLite)

```sql
candidates        -- name, email, skills, experience, cgpa, resume_text
analysis_sessions -- job_description, status
results           -- lcs_score, knapsack_value, rank, status, matched_keywords
interviews        -- date, start_time, end_time, interviewer
```

---

## 💡 Tips

- Upload 5–20 resumes for best results
- The more detailed the job description, the better LCS scoring works
- CGPA values on 10-point scale are auto-converted to 4.0 scale
- Interview slots are auto-scheduled starting next Monday, Mon–Fri, 09:00–17:00

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, Flask 3, SQLite |
| PDF Parsing | PyPDF2, pdfminer.six |
| Frontend | React 18 (CDN), DM Sans + Syne fonts |
| Database | SQLite (zero config) |
| Algorithms | Pure Python (no ML dependencies) |
