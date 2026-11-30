import os, re
from urllib.parse import quote
from autopush import sh


def _slug(folder):
    url = sh(["git", "remote", "get-url", "origin"], folder, check=False).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return (m.group(1), m.group(2)) if m else (None, None)


def _read(folder, rel, limit=200_000):
    try:
        with open(os.path.join(folder, rel), encoding="utf-8", errors="ignore") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def _files(folder):
    out = sh(["git", "-c", "core.quotepath=off", "ls-files"], folder, check=False).stdout
    return out.splitlines()


def analyze(folder):
    files = _files(folder)
    py = [f for f in files if f.endswith(".py")]
    info = {"options": [], "st_main": None, "web": None}

    # Streamlit
    pref = ("app.py", "streamlit_app.py", "main.py")
    for f in sorted(py, key=lambda x: (os.path.basename(x) not in pref, x)):
        if re.search(r"^\s*(import streamlit|from streamlit)", _read(folder, f), re.M):
            info["st_main"] = f
            break

    # Flask / FastAPI
    if not info["st_main"]:
        for f in py:
            m = re.search(r"^(\w+)\s*=\s*(Flask|FastAPI)\(", _read(folder, f), re.M)
            if m:
                mod = f[:-3].replace("/", ".")
                info["web"] = (m.group(2), f"{mod}:{m.group(1)}")
                break

    has_index = "index.html" in files
    pkg = _read(folder, "package.json")
    is_node = '"build"' in pkg

    if info["st_main"]:
        info["options"].append(dict(
            id="streamlit", label="Streamlit Community Cloud (ek click confirm)"))
    if info["web"]:
        info["options"].append(dict(
            id="render", label="Render (Flask/FastAPI web app, ek click confirm)"))
    if has_index:
        info["options"].append(dict(
            id="pages", label="GitHub Pages (poora automatic, static site)"))
    if has_index or is_node:
        info["options"].append(dict(
            id="netlify", label="Netlify (static/React site, ek click confirm)"))
    return info


def run(folder, opt_id):
    info = analyze(folder)
    user, repo = _slug(folder)
    if not user:
        print("GitHub remote nahi mila, pehle push karo")
        return None
    branch = sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], folder,
                check=False).stdout.strip() or "main"

    if opt_id == "streamlit":
        print("Streamlit ki API nahi hoti. Link khol ke ek baar 'Deploy' daba "
              "(GitHub se login hona chahiye).")
        return (f"https://share.streamlit.io/deploy?repository={user}/{repo}"
                f"&branch={branch}&mainModule={quote(info['st_main'])}")

    if opt_id == "pages":
        priv = sh(["gh", "repo", "view", f"{user}/{repo}", "--json", "isPrivate",
                   "--jq", ".isPrivate"], folder, check=False).stdout.strip()
        if priv == "true":
            print("Repo private hai, free GitHub Pages public repo par chalta hai.")
            return None
        r = sh(["gh", "api", "-X", "POST", f"repos/{user}/{repo}/pages",
                "-f", f"source[branch]={branch}", "-f", "source[path]=/"],
               folder, check=False)
        txt = (r.stdout + r.stderr).strip()
        if r.returncode != 0 and "already" not in txt.lower():
            print("Pages enable nahi hua:", txt)
            return None
        print("GitHub Pages ON ho gaya. Site live hone mein 1-2 minute lag sakte hain.")
        return f"https://{user}.github.io/{repo}/"

    if opt_id == "render":
        kind, target = info["web"]
        if kind == "Flask":
            extra, start = "pip install gunicorn", f"gunicorn {target}"
        else:
            extra, start = ("pip install uvicorn",
                            f"uvicorn {target} --host 0.0.0.0 --port $PORT")
        path = os.path.join(folder, "render.yaml")
        if not os.path.exists(path):
            if not os.path.exists(os.path.join(folder, "requirements.txt")):
                print("Dhyan: requirements.txt nahi mila, Render build fail ho sakta hai.")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(
                    "services:\n"
                    "  - type: web\n"
                    f"    name: {repo.lower()}\n"
                    "    runtime: python\n"
                    "    plan: free\n"
                    f"    buildCommand: pip install -r requirements.txt && {extra}\n"
                    f"    startCommand: {start}\n")
            print("render.yaml bana diya")
        sh(["git", "add", "render.yaml"], folder, check=False)
        if sh(["git", "status", "--porcelain"], folder, check=False).stdout.strip():
            sh(["git", "commit", "-m", "Add render.yaml"], folder, check=False)
        r = sh(["git", "push", "origin", "HEAD"], folder, check=False)
        if r.returncode != 0:
            print("render.yaml push nahi hua:", r.stderr.strip())
            return None
        print("Link khol ke Render par apply/deploy daba (GitHub se login hona chahiye).")
        return f"https://render.com/deploy?repo=https://github.com/{user}/{repo}"

    if opt_id == "netlify":
        print("Link khol ke Netlify par ek baar confirm kar.")
        return f"https://app.netlify.com/start/deploy?repository=https://github.com/{user}/{repo}"

    return None