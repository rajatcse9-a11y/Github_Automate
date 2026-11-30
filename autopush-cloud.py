import argparse, json, os, re, socket, subprocess, sys, urllib.request
from datetime import datetime
import urllib.error

# MODEL = "llama-3.3-70b-versatile"
MODEL = "openai/gpt-oss-120b"
README_PROMPT = (
    "Write a clear GitHub README.md in markdown: title, short description, "
    "features, tech stack, setup, usage. Only use facts visible in the given "
    "files. Output only the markdown.")
META_PROMPT = (
    'Reply ONLY with JSON like {"description": "one line, max 120 chars", '
    '"topics": ["3 to 6 lowercase github topics"]}. Use only facts visible '
    "in the given files.")


def sh(args, cwd, check=True):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(f"Error: {' '.join(args)}\n{r.stderr.strip()}")
        sys.exit(1)
    return r


def online():
    try:
        socket.create_connection(("github.com", 443), timeout=5).close()
        return True
    except OSError:
        return False


def call_groq(system, user):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        print("GROQ_API_KEY set nahi hai, LLM wala kaam skip")
        return None
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "system", "content": system},
        {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}",
                 "Content-Type": "application/json",
                 "User-Agent": "autopush/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)["choices"][0]["message"]["content"]

    except urllib.error.HTTPError as e:
        print("Groq API Error:", e.code)
        print("Response:", e.read().decode("utf-8", errors="ignore"))
        return None
    except Exception as e:
        print(f"LLM call fail hua: {e}")
        return None    
    # except Exception as e:
    #     print(f"LLM call fail hua: {e}")
    #     return None


def project_summary(folder, name):
    # git ls-files => .gitignore wali files (.env etc.) LLM ko nahi jaati
    files = sh(["git", "ls-files"], folder).stdout.splitlines()
    text = f"Project name: {name}\n\nFile list:\n" + "\n".join(files[:80]) + "\n\n"
    budget = 6000
    for f in files:
        if budget <= 0:
            break
        base = os.path.basename(f)
        if f.endswith(".py") or base in ("requirements.txt", "package.json"):
            with open(os.path.join(folder, f), errors="ignore") as fh:
                chunk = fh.read(1500)
            text += f"--- {f} ---\n{chunk}\n\n"
            budget -= len(chunk)
    return text


def make_readme(folder, name):
    md = call_groq(README_PROMPT, project_summary(folder, name))
    if not md:
        return False
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    print("README.md generate ho gaya")
    return True


def make_meta(folder, name):
    out = call_groq(META_PROMPT, project_summary(folder, name))
    if not out:
        return "", []
    try:
        data = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        desc = str(data.get("description", ""))[:340]
        topics = [re.sub(r"[^a-z0-9-]", "-", str(t).lower()).strip("-")
                  for t in data.get("topics", [])][:6]
        return desc, [t for t in topics if t]
    except Exception:
        return "", []


def edit_meta(folder, desc, topics):
    args = ["gh", "repo", "edit"]
    if desc:
        args += ["--description", desc]
    for t in topics:
        args += ["--add-topic", t]
    if len(args) > 3:
        sh(args, folder, check=False)


def push(folder, private=False, desc="", topics=None, readme=False, auto=False):
    topics = topics or []
    readme = readme or auto
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        print("Folder nahi mila:", folder)
        sys.exit(1)
    name = re.sub(r"[^A-Za-z0-9._-]+", "-",
                  os.path.basename(folder)).strip("-")

    if not os.path.exists(os.path.join(folder, ".git")):
        sh(["git", "init", "-b", "main"], folder)
    sh(["git", "add", "."], folder)

    if readme and not os.path.exists(os.path.join(folder, "README.md")):
        if make_readme(folder, name):
            sh(["git", "add", "README.md"], folder)

    has_commits = sh(["git", "rev-parse", "HEAD"], folder,
                     check=False).returncode == 0
    if sh(["git", "status", "--porcelain"], folder).stdout.strip():
        msg = ("Update " + datetime.now().strftime("%Y-%m-%d %H:%M")
               if has_commits else "Initial commit")
        sh(["git", "commit", "-m", msg], folder)
    else:
        print("Koi naya change nahi")

    if not online():
        print("Internet nahi hai. Commit local save ho gaya, net aane par dobara chala.")
        return

    remotes = sh(["git", "remote"], folder).stdout.split()
    if "origin" in remotes:
        sh(["git", "push", "-u", "origin", "HEAD"], folder)
        print("Existing repo par push ho gaya")
    else:
        user = sh(["gh", "api", "user", "--jq", ".login"], folder).stdout.strip()
        exists = sh(["gh", "repo", "view", f"{user}/{name}"], folder,
                    check=False).returncode == 0
        if exists:
            print(f"Repo '{name}' GitHub par already hai, usi se connect kar raha hu")
            sh(["git", "remote", "add", "origin",
                f"https://github.com/{user}/{name}.git"], folder)
            r = sh(["git", "push", "-u", "origin", "HEAD"], folder, check=False)
            if r.returncode != 0:
                print("Push reject hua (remote par alag files hain).\n"
                      "Pehle ye chala: git pull origin main --allow-unrelated-histories")
                sys.exit(1)
        else:
            sh(["gh", "repo", "create", name,
                "--private" if private else "--public",
                "--source=.", "--remote=origin", "--push"], folder)
            print(f"Repo ban gaya: {name}")

    # --auto: description sirf tab banegi jab repo par pehle se na ho
    if auto and not desc:
        cur = sh(["gh", "repo", "view", "--json", "description",
                  "--jq", ".description"], folder, check=False).stdout.strip()
        if not cur:
            desc, auto_topics = make_meta(folder, name)
            topics = topics or auto_topics
    edit_meta(folder, desc, topics)
    print("Done!")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--desc", default="")
    ap.add_argument("--topics", default="", help="comma separated")
    ap.add_argument("--readme", action="store_true")
    ap.add_argument("--auto", action="store_true",
                    help="README + description + topics LLM se")
    a = ap.parse_args()
    path = a.path or input("Folder path: ").strip().strip('"')
    topics = [t.strip() for t in a.topics.split(",") if t.strip()]
    push(path, a.private, a.desc, topics, a.readme, a.auto)