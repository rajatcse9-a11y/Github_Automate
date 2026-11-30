# Github_Automate 🤖

A lightweight collection of Python utilities that automate common GitHub workflows – from generating a polished README with an LLM, updating repository metadata, to creating one‑click deployment links for Streamlit, GitHub Pages, Render, and Netlify.

---

## 🚀 Overview

`Github_Automate` helps you speed‑up the repetitive parts of managing a GitHub repository:

| ✅ | What it does |
|---|---------------|
| **README generation** | Uses the Groq LLM (or any OpenAI‑compatible endpoint) to create a professional `README.md` based on the files in the repo. |
| **Metadata editing** | Updates the repository description and topics via the GitHub CLI (`gh`). |
| **One‑click deployments** | Detects Streamlit, Flask/FastAPI, static sites and returns ready‑to‑use deployment URLs for Streamlit Cloud, GitHub Pages, Render, or Netlify. |
| **Convenient CLI** | All actions are exposed through simple command‑line arguments. |

The scripts are pure Python, require no external services other than optional LLM access and the GitHub CLI.

---

## ✨ Features

- **Automatic README creation** – Generates a markdown README that follows a polished AI/ML portfolio style.  
- **Repository meta‑management** – Sets description and up to six GitHub topics automatically.  
- **Deployment helpers** – Detects the type of project (Streamlit, Flask/FastAPI, static) and prints the appropriate deployment URL.  
- **Offline‑friendly** – If no internet connection or no `GROQ_API_KEY` is set, the scripts skip LLM calls gracefully.  
- **Cross‑platform** – Works on Windows, macOS, and Linux (uses `subprocess` and standard libraries only).  

---

## 🛠️ Tech Stack

| Technology | Badge |
|------------|-------|
| Python 3.10+ | ![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python) |
| GitHub CLI (`gh`) | ![GitHub CLI](https://img.shields.io/badge/gh-CLI-181717?logo=github) |
| Groq / OpenAI API (optional) | ![API](https://img.shields.io/badge/API-Groq%2FOpenAI-lightgrey) |
| argparse | Built‑in |
| subprocess | Built‑in |
| urllib | Built‑in |

---

## 📂 Project Structure

```
Github_Automate/
├── autopush-cloud.py      # LLM‑driven README & metadata generation (cloud mode)
├── autopush.py           # Core CLI implementation (local mode)
├── autopush_ui.pyw       # Windows GUI wrapper (uses .pyw for silent console)
├── comand.txt            # Placeholder for custom commands (user‑editable)
└── deploy.py             # Detects project type & builds deployment URLs
```

*Only the files shown above exist in the repository.*

---

## 🔍 Workflow

1. **Prepare your repository** – Ensure all source files you want documented are committed.  
2. **(Optional) Set LLM credentials** – Export `GROQ_API_KEY` (or any compatible OpenAI key) to enable automatic README generation.  
3. **Run the CLI** – Use `python autopush.py` (or `python autopush-cloud.py` for cloud mode) to:
   - Generate a `README.md` based on the current file tree.  
   - Update the repository description and topics via `gh`.  
   - Print deployment URLs for the detected framework.  
4. **Commit & push** – Add the generated `README.md` (and any other changes) and push to GitHub.  

The `deploy.py` script can be called directly (`python deploy.py <repo_path> <option_id>`) to obtain a one‑click link for the chosen deployment platform.

---

## 💻 Installation

```bash
# 1️⃣ Clone the repository
git clone https://github.com/rajatcse9-a11y/Github_Automate.git
cd Github_Automate

# 2️⃣ (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # on Windows: .venv\Scripts\activate

# 3️⃣ Install the GitHub CLI (if not already installed)
# macOS
brew install gh
# Ubuntu
sudo apt-get install gh
# Windows – use winget or download from https://cli.github.com/

# 4️⃣ (Optional) Install Groq/OpenAI dependencies if you plan to use LLM features
pip install --upgrade pip
pip install httpx   # only needed for custom API calls; the scripts use urllib

# 5️⃣ Authenticate the GitHub CLI
gh auth login
```

> **Note:** The scripts rely only on the Python standard library, so no additional `requirements.txt` is required unless you add extra functionality.

---

## ▶️ Run the Application

### Local mode (no LLM)

```bash
python autopush.py --help
# Example: generate README and update metadata
python autopush.py --folder . --readme --meta
```

### Cloud mode (LLM‑enabled)

```bash
export GROQ_API_KEY=your_groq_api_key   # or set in your OS environment
python autopush-cloud.py --folder . --readme --meta
```

### Deployment helper

```bash
# Detect project type and get a deployment URL
python deploy.py . streamlit   # prints Streamlit Cloud link
python deploy.py . pages       # prints GitHub Pages link (if index.html exists)
python deploy.py . render      # prints Render link for Flask/FastAPI
python deploy.py . netlify     # prints Netlify link for static/React sites
```

All scripts provide helpful console output and exit with a clear status code.

---

## 🔮 Future Improvements

- **Add a `requirements.txt` generator** – automatically list third‑party packages used in the repo.  
- **Support additional deployment platforms** (e.g., Vercel, Railway).  
- **Interactive GUI** – expand `autopush_ui.pyw` into a full‑featured desktop app.  
- **Unit tests & CI** – integrate GitHub Actions to validate the automation on every push.  
- **Configurable prompts** – allow users to supply custom LLM prompts for README style.

---

## 👨‍💻 Author

**Rajat Maurya**  
AI/ML Enthusiast | Machine Learning | Deep Learning  

- GitHub: <https://github.com/rajatcse9-a11y>  
- LinkedIn: <https://www.linkedin.com/in/rajat-maurya-6a6b72354/>

---

⭐ If you find this project interesting, feel free to star the repository!
