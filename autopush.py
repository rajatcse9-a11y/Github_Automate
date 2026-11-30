import argparse
import json
import os
import re
import socket
import subprocess
import sys
import urllib.request
import urllib.error
from datetime import datetime

from scaffold import ensure_gitignore, ensure_requirements, drop_big_files


# =========================================================
# CONFIGURATION
# =========================================================

MODEL = "openai/gpt-oss-120b"

GITHUB_USERNAME = "rajatcse9-a11y"
LINKEDIN_URL = "https://www.linkedin.com/in/rajat-maurya-6a6b72354/"

README_PROMPT = """
You are a professional GitHub README designer and technical documentation engineer.

Create a premium, visually attractive, professional GitHub README.md
for the given project.

REFERENCE STYLE:
The README must look like a polished AI/ML developer portfolio project.

Use:
- Emojis in headings
- Clean Markdown formatting
- Professional writing
- GitHub-compatible badges
- Proper spacing
- Tables where useful
- Code blocks
- Organized sections
- Attractive but not excessive decoration

MANDATORY README STRUCTURE:

# Project Title with emoji

Short professional introduction.

Live Demo (only if actually available)

## 🚀 Overview

## ✨ Features

## 🧠 Model Architecture / Technical Details
Include only if relevant.

## 🛠️ Tech Stack

Use badges for relevant technologies.

## 📂 Project Structure

Use the EXACT folder structure provided in the input.
Do not invent files or folders.

## 📊 Model Training / Implementation
Include only if relevant and supported by files.

## 🔍 Workflow / Prediction / API
Adapt this section according to project type.

## 💻 Installation

Provide accurate setup commands based on project files.

## ▶️ Run the Application

Provide the correct run command based on the actual project.

## 📈 Results / Evaluation
Only include real metrics if present in the provided files.

## 🔮 Future Improvements

Suggest realistic improvements related to the project.

## 👨‍💻 Author

**Rajat Maurya**

AI/ML Enthusiast | Machine Learning | Deep Learning

GitHub:
https://github.com/rajatcse9-a11y

LinkedIn:
https://www.linkedin.com/in/rajat-maurya-6a6b72354/

End with:

---
⭐ If you find this project interesting, feel free to star the repository!

IMPORTANT RULES:

1. Only use information supported by the project files.
2. Never invent accuracy, metrics, features or results.
3. Do not invent folder structure.
4. Do not invent dataset details.
5. Do not invent APIs or endpoints.
6. Make README project-specific.
7. Remove sections irrelevant to the project.
8. Include a professional folder tree.
9. Use technology badges only for technologies actually used.
10. Keep the README detailed, clean and professional.
11. Return ONLY README markdown.
"""


META_PROMPT = """
Analyze the project information.

Return ONLY valid JSON:

{
  "description": "Professional repository description, maximum 120 characters",
  "topics": ["topic1", "topic2", "topic3"]
}

Rules:
- Description must be suitable for GitHub.
- Topics must be lowercase.
- Use 3 to 6 relevant GitHub topics.
- Use only technologies and facts supported by the project.
- No markdown.
"""


# =========================================================
# EXCLUDED FILES / DIRECTORIES
# =========================================================

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
    "site-packages",
    "venv310",
    "venv311",
}

EXCLUDED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "credentials.json",
    "secrets.json",
}

MAX_FILE_SIZE = 100_000


# =========================================================
# SHELL HELPER
# =========================================================


ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"}


def sh(args, cwd, check=True):
    result = subprocess.run(
        args, cwd=cwd, capture_output=True, text=True,
        stdin=subprocess.DEVNULL, env=ENV
    )
    if check and result.returncode != 0:
        print(f"\nCommand failed: {' '.join(args)}")
        if result.stderr:
            print(result.stderr.strip())
        sys.exit(1)
    return result    


# =========================================================
# INTERNET CHECK
# =========================================================

def online():

    try:
        socket.create_connection(
            ("github.com", 443),
            timeout=5
        ).close()

        return True

    except OSError:
        return False


# =========================================================
# FILE SAFETY
# =========================================================

def is_safe_file(filepath):

    name = os.path.basename(filepath).lower()

    if name in EXCLUDED_FILES:
        return False

    if name.endswith((".pyc", ".pyo")):
        return False

    if name.endswith((".pkl", ".pickle")):
        return False

    if name.endswith((".h5", ".keras", ".onnx", ".pt", ".pth")):
        return False

    if name.endswith((".zip", ".rar", ".7z", ".tar", ".gz")):
        return False

    if name.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        return False

    if name.endswith((".mp4", ".mov", ".avi")):
        return False

    if name.endswith((".pdf", ".docx", ".xlsx")):
        return False

    if name.endswith((".exe", ".dll", ".bin")):
        return False

    if name.endswith((".db", ".sqlite", ".sqlite3")):
        return False

    return True


# =========================================================
# PROJECT TREE
# =========================================================

def get_project_tree(folder):

    lines = []

    root_name = os.path.basename(os.path.abspath(folder))

    lines.append(f"{root_name}/")

    for root, dirs, files in os.walk(folder):

        dirs[:] = sorted(
            d for d in dirs
            if d not in EXCLUDED_DIRS
            and not d.startswith(".")
        )

        relative = os.path.relpath(root, folder)

        depth = 0 if relative == "." else relative.count(os.sep) + 1

        dirs.sort()
        files.sort()

        if depth > 4:
            dirs[:] = []
            continue

        if relative != ".":
            lines.append(
                "│   " * (depth - 1)
                + "├── "
                + os.path.basename(root)
                + "/"
            )

        visible_files = [
            f for f in files
            if is_safe_file(f)
        ]

        for file in visible_files:

            lines.append(
                "│   " * depth
                + "├── "
                + file
            )

    return "\n".join(lines)


# =========================================================
# PROJECT SUMMARY
# =========================================================

def project_summary(folder, name):

    tracked = sh(
        ["git", "ls-files"],
        folder,
        check=False
    ).stdout.splitlines()

    tree = get_project_tree(folder)

    text = f"""
PROJECT NAME:
{name}

ACTUAL PROJECT STRUCTURE:
{tree}

TRACKED FILES:
{chr(10).join(tracked[:120])}

PROJECT FILE CONTENT:
"""

    budget = 12000

    important_files = [
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "README.md",
    ]

    candidates = []

    for f in tracked:

        base = os.path.basename(f)

        if (
            f.endswith(".py")
            or base in important_files
            or f.endswith(".yaml")
            or f.endswith(".yml")
        ):
            candidates.append(f)

    # Prioritize configuration and entry-point files
    candidates.sort(
        key=lambda f: (
            0 if os.path.basename(f) in important_files else 1,
            f
        )
    )

    for file in candidates:

        if budget <= 0:
            break

        full_path = os.path.join(folder, file)

        if not os.path.isfile(full_path):
            continue

        if not is_safe_file(file):
            continue

        try:

            size = os.path.getsize(full_path)

            if size > MAX_FILE_SIZE:
                continue

            with open(
                full_path,
                "r",
                encoding="utf-8",
                errors="ignore"
            ) as fh:

                content = fh.read(min(budget, 4000))

            text += f"\n--- FILE: {file} ---\n"
            text += content
            text += "\n"

            budget -= len(content)

        except Exception:
            continue

    return text


# =========================================================
# GROQ API
# =========================================================

def call_groq(system, user):

    key = os.environ.get("GROQ_API_KEY")

    if not key:

        print("GROQ_API_KEY set nahi hai. AI operation skip.")
        return None

    body = json.dumps({

        "model": MODEL,

        "messages": [
            {
                "role": "system",
                "content": system
            },
            {
                "role": "user",
                "content": user
            }
        ],

        "temperature": 0.3

    }).encode("utf-8")

    req = urllib.request.Request(

        "https://api.groq.com/openai/v1/chat/completions",

        data=body,

        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "autopush/2.0"
        }
    )

    try:

        with urllib.request.urlopen(
            req,
            timeout=90
        ) as response:

            data = json.load(response)

            return data["choices"][0]["message"]["content"]

    except urllib.error.HTTPError as error:

        print(f"\nGroq API Error: {error.code}")

        response_body = error.read().decode(
            "utf-8",
            errors="ignore"
        )

        print("Response:", response_body)

        return None

    except Exception as error:

        print("LLM call fail hua:", error)

        return None


# =========================================================
# README GENERATION
# =========================================================

def make_readme(folder, name):

    print("Project scan ho raha hai...")
    
    summary = project_summary(folder, name)

    print("AI README generate kar raha hai...")

    md = call_groq(
        README_PROMPT,
        summary
    )

    if not md:
        return False

    # Remove accidental markdown wrapping
    md = md.strip()

    if md.startswith("```markdown"):
        md = md[len("```markdown"):].strip()

    elif md.startswith("```md"):
        md = md[len("```md"):].strip()

    if md.endswith("```"):
        md = md[:-3].strip()

    readme_path = os.path.join(
        folder,
        "README.md"
    )

    with open(
        readme_path,
        "w",
        encoding="utf-8"
    ) as fh:

        fh.write(md + "\n")

    print("Professional README.md generate ho gaya.")

    return True


# =========================================================
# GITHUB DESCRIPTION + TOPICS
# =========================================================

def make_meta(folder, name):

    summary = project_summary(folder, name)

    out = call_groq(
        META_PROMPT,
        summary
    )

    if not out:
        return "", []

    try:

        match = re.search(
            r"\{.*\}",
            out,
            re.S
        )

        if not match:
            return "", []

        data = json.loads(match.group(0))

        description = str(
            data.get("description", "")
        ).strip()[:120]

        topics = [

            re.sub(
                r"[^a-z0-9-]",
                "-",
                str(topic).lower()
            ).strip("-")

            for topic in data.get("topics", [])

        ][:6]

        topics = [
            topic for topic in topics
            if topic
        ]

        return description, topics

    except Exception as error:

        print("Metadata parsing error:", error)

        return "", []


# =========================================================
# GITHUB REPOSITORY METADATA
# =========================================================

def edit_meta(folder, description, topics):

    args = [
        "gh",
        "repo",
        "edit"
    ]

    if description:

        args.extend([
            "--description",
            description
        ])

    for topic in topics:

        args.extend([
            "--add-topic",
            topic
        ])

    if len(args) > 3:

        sh(
            args,
            folder,
            check=False
        )


# =========================================================
# PUSH
# =========================================================

def push(
    folder,
    private=False,
    desc="",
    topics=None,
    readme=False,
    auto=False
):

    topics = topics or []

    readme = readme or auto

    folder = os.path.abspath(folder)

    if not os.path.isdir(folder):

        print("Folder nahi mila:", folder)

        sys.exit(1)

    name = re.sub(
        r"[^A-Za-z0-9._-]+",
        "-",
        os.path.basename(folder)
    ).strip("-")

    # Initialize Git
    if not os.path.exists(
        os.path.join(folder, ".git")
    ):

        sh(
            ["git", "init", "-b", "main"],
            folder
        )

    # Add files
    # sh(
    #     ["git", "add", "."],
    #     folder
    # )

        # .gitignore + requirements.txt (project ke hisaab se)
    had_commits = sh(["git", "rev-parse", "HEAD"], folder,
                     check=False).returncode == 0
    if ensure_gitignore(folder) and had_commits:
        # purane commit mein jo files track ho gayi thi unhe hatao
        sh(["git", "rm", "-r", "--cached", "-q", "."], folder)
    if readme:
        ensure_requirements(folder)

    # Add files
    sh(["git", "add", "."], folder)
    drop_big_files(folder, sh)

    # README generation
    readme_path = os.path.join(
        folder,
        "README.md"
    )

    if readme and not os.path.exists(readme_path):

        if make_readme(folder, name):

            sh(
                ["git", "add", "README.md"],
                folder
            )

    # Commit changes
    has_commits = (
        sh(
            ["git", "rev-parse", "HEAD"],
            folder,
            check=False
        ).returncode == 0
    )

    if sh(
        ["git", "status", "--porcelain"],
        folder
    ).stdout.strip():

        message = (

            "Update "
            + datetime.now().strftime("%Y-%m-%d %H:%M")

            if has_commits

            else "Initial commit"
        )

        sh(
            ["git", "commit", "-m", message],
            folder
        )

    else:

        print("Koi naya change nahi")

    # Internet check
    if not online():

        print(
            "Internet nahi hai. Commit local save ho gaya, "
            "net aane par dobara chala."
        )

        return

    # Existing remote
    remotes = sh(
        ["git", "remote"],
        folder
    ).stdout.split()

    if "origin" in remotes:

                r = sh(["git", "push", "-u", "origin", "HEAD"], folder, check=False)
                if r.returncode != 0 and ("fetch first" in r.stderr or "non-fast-forward" in r.stderr):
                    print("Remote par naye commits hain, pehle merge kar raha hu (rebase)...")
                    br = sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], folder).stdout.strip()
                    p = sh(["git", "pull", "--rebase", "origin", br], folder, check=False)
                    if p.returncode != 0:
                        sh(["git", "rebase", "--abort"], folder, check=False)
                        print("Auto merge nahi hua (conflict hai). Manually chala:\n"
                           f"git pull --rebase origin {br}")
                sys.exit(1)
                r = sh(["git", "push", "-u", "origin", "HEAD"], folder, check=False)
                if r.returncode != 0:
                    print(r.stderr.strip())
                    sys.exit(1)
                    print("Existing repo par push ho gaya")

    else:

        # Get GitHub username
        user = sh(
            ["gh", "api", "user", "--jq", ".login"],
            folder
        ).stdout.strip()

        # Check repo exists
        exists = (
            sh(
                [
                    "gh",
                    "repo",
                    "view",
                    f"{user}/{name}"
                ],
                folder,
                check=False
            ).returncode == 0
        )

        if exists:

            print(
                f"Repo '{name}' already exists. Connecting..."
            )

            sh(
                [
                    "git",
                    "remote",
                    "add",
                    "origin",
                    f"https://github.com/{user}/{name}.git"
                ],
                folder
            )

            result = sh(
                [
                    "git",
                    "push",
                    "-u",
                    "origin",
                    "HEAD"
                ],
                folder,
                check=False
            )

            if result.returncode != 0:

                print(
                    "Push reject hua. Remote par alag files hain.\n"
                    "Git history check karke pull karna padega."
                )

                sys.exit(1)

        else:

            sh(
                [
                    "gh",
                    "repo",
                    "create",
                    name,
                    "--private" if private else "--public",
                    "--source=.",
                    "--remote=origin",
                    "--push"
                ],
                folder
            )

            print(
                f"GitHub repo ban gaya: {name}"
            )

    # Auto description and topics
    if auto and not desc:

        current_desc = sh(
            [
                "gh",
                "repo",
                "view",
                "--json",
                "description",
                "--jq",
                ".description"
            ],
            folder,
            check=False
        ).stdout.strip()

        if not current_desc:

            print("Repository metadata generate ho raha hai...")

            desc, auto_topics = make_meta(
                folder,
                name
            )

            topics = topics or auto_topics

    # Edit repository metadata
    edit_meta(
        folder,
        desc,
        topics
    )

    print("Done!")


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="GitHub AutoPush + AI README Generator"
    )

    parser.add_argument(
        "path",
        nargs="?"
    )

    parser.add_argument(
        "--private",
        action="store_true"
    )

    parser.add_argument(
        "--desc",
        default=""
    )

    parser.add_argument(
        "--topics",
        default="",
        help="Comma separated GitHub topics"
    )

    parser.add_argument(
        "--readme",
        action="store_true"
    )

    parser.add_argument(
        "--auto",
        action="store_true",
        help="Generate README, description and topics using AI"
    )

    args = parser.parse_args()

    path = (
        args.path
        or input("Folder path: ").strip().strip('"')
    )

    topics = [
        topic.strip()
        for topic in args.topics.split(",")
        if topic.strip()
    ]

    push(
        path,
        args.private,
        args.desc,
        topics,
        args.readme,
        args.auto
    )
