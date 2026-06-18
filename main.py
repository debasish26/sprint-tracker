import json
import os
from datetime import datetime
import http.server
import socketserver
import urllib.request
import urllib.error
import webbrowser
import threading

# Resolve paths relative to the script's directory so it works correctly from any running location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(SCRIPT_DIR, "tracker_data.json")
HTML_FILE = os.path.join(SCRIPT_DIR, "icpc_progress_dashboard.html")
PORT = int(os.environ.get("PORT", 5050))

# Preloaded list of the 25 problems provided earlier
PROBLEMS_LIST = [
    {"id": "1354C1", "name": "Simple Polygon Embedding (Easy)", "cat": "Constructive & Array"},
    {"id": "1883D", "name": "In Love", "cat": "Constructive & Array"},
    {"id": "1873G", "name": "AB Flipping", "cat": "Constructive & Array"},
    {"id": "1703G", "name": "Good Key, Bad Key", "cat": "Constructive & Array"},
    {"id": "1619D", "name": "New Year's Concert", "cat": "Constructive & Array"},
    {"id": "1555C", "name": "Coin Rows", "cat": "Constructive & Array"},
    {"id": "1475C", "name": "Ball in Berland", "cat": "Math & Number Theory"},
    {"id": "1360E", "name": "Polygon", "cat": "Math & Number Theory"},
    {"id": "1624D", "name": "Palindromes Coloring", "cat": "Math & Number Theory"},
    {"id": "1490E", "name": "Accidental Victory", "cat": "Math & Number Theory"},
    {"id": "1538C", "name": "Number of Pairs", "cat": "Math & Number Theory"},
    {"id": "1335D", "name": "Anti-Sudoku", "cat": "Math & Number Theory"},
    {"id": "1676G", "name": "White-Black Balanced Subtrees", "cat": "Binary Search & Pointers"},
    {"id": "1722D", "name": "Line", "cat": "Binary Search & Pointers"},
    {"id": "1692G", "name": "2^Sort", "cat": "Binary Search & Pointers"},
    {"id": "1850F", "name": "We Were Both Children", "cat": "Binary Search & Pointers"},
    {"id": "1520E", "name": "Arranging The Sheep", "cat": "Binary Search & Pointers"},
    {"id": "1360D", "name": "Buying Shovels", "cat": "Binary Search & Pointers"},
    {"id": "1843D", "name": "Apple Tree", "cat": "Advanced Mixed Logic"},
    {"id": "1742E", "name": "Scuza", "cat": "Advanced Mixed Logic"},
    {"id": "1676H2", "name": "Maximum Crossings (Hard)", "cat": "Advanced Mixed Logic"},
    {"id": "1551B2", "name": "Wonderful Coloring - 2", "cat": "Advanced Mixed Logic"},
    {"id": "1352E", "name": "Special Elements", "cat": "Advanced Mixed Logic"},
    {"id": "1324D", "name": "Pair of Topics", "cat": "Advanced Mixed Logic"},
    {"id": "1475D", "name": "Cleaning the Phone", "cat": "Advanced Mixed Logic"},

    # Copy and append these inside the existing PROBLEMS_LIST array in your icpc_tracker.py file:
    # {"id": "1914D", "name": "Three Activities", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1857D", "name": "Strong Vertices", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1846D", "name": "Rudolph and Christmas Tree", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1822D", "name": "Super-Permutation", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1800E2", "name": "Unforgivable Curse (Hard)", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1791G1", "name": "Teleporters (Easy)", "cat": "Advanced Greedy & Ad-Hoc"},
    # {"id": "1872E", "name": "Data Structures Fan", "cat": "Advanced Math & Bitwise"},
    # {"id": "1722E", "name": "Counting Rectangles", "cat": "Advanced Math & Bitwise"},
    # {"id": "1614C", "name": "Divan and a New Project", "cat": "Advanced Math & Bitwise"},
    # {"id": "1559C", "name": "Mocha and Hiking", "cat": "Advanced Math & Bitwise"},
    # {"id": "1512E", "name": "Permutation Game", "cat": "Advanced Math & Bitwise"},
    # {"id": "1490F", "name": "Equalize the Array", "cat": "Advanced Math & Bitwise"},
    # {"id": "1907D", "name": "Jump Dance", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1809C", "name": "Sum on Subarrays", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1760F", "name": "Quests", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1692F", "name": "3SUM", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1619C", "name": "Wrong Addition", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1547E", "name": "Air Conditioners", "cat": "Binary Search & Pointers Expansion"},
    # {"id": "1806C", "name": "XOR-Distance", "cat": "DP & DFS Frameworks"},
    # {"id": "1741D", "name": "Masha and a Beautiful Tree", "cat": "DP & DFS Frameworks"},
    # {"id": "1669H", "name": "Maximal AND", "cat": "DP & DFS Frameworks"},
    # {"id": "1520F1", "name": "Guess the K-th Zero", "cat": "DP & DFS Frameworks"},
    # {"id": "1433E", "name": "Two Round Houses", "cat": "DP & DFS Frameworks"},
    # {"id": "1363B", "name": "Subsequence Hate", "cat": "DP & DFS Frameworks"},
    # {"id": "1336A", "name": "Linova and Kingdom", "cat": "DP & DFS Frameworks"}
]

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
            # Migration check
            if isinstance(raw, dict) and "problems" in raw and "handle" in raw:
                if "last_sync" not in raw:
                    raw["last_sync"] = "Never synced"
                return raw
            elif isinstance(raw, dict):
                # Migrate old format to new format
                return {
                    "handle": "strangerr01",
                    "last_sync": "Never synced",
                    "problems": raw
                }
    # Default initial state
    return {
        "handle": "strangerr01",
        "last_sync": "Never synced",
        "problems": {p["id"]: {"status": "Unsolved", "attempts": 0, "date": ""} for p in PROBLEMS_LIST}
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def generate_html(data):
    import re as _re
    problems_data = data["problems"]
    handle = data["handle"]
    last_sync = data.get("last_sync", "Never synced")

    solved_count = sum(1 for p in problems_data.values() if p["status"] != "Unsolved")
    first_go_count = sum(1 for p in problems_data.values() if p["status"] == "First-Go Success")
    rate = (first_go_count / solved_count * 100) if solved_count > 0 else 0.0
    progress_percent = (solved_count / len(PROBLEMS_LIST) * 100) if len(PROBLEMS_LIST) > 0 else 0.0

    # Build table rows
    rows_html = ""
    for p in PROBLEMS_LIST:
        p_id = p["id"]
        p_data = problems_data.get(p_id, {"status": "Unsolved", "attempts": 0, "date": ""})
        m = _re.match(r"^(\d+)(.+)$", p_id)
        cf_link = f"https://codeforces.com/problemset/problem/{m.group(1)}/{m.group(2)}" if m else "https://codeforces.com/problemset"

        status_raw = p_data["status"]
        attempts_display = str(p_data["attempts"]) if p_data["attempts"] > 0 else "-"
        date_display = p_data["date"] if p_data["date"] else "-"

        # Determine category class for styling
        cat_lower = p["cat"].lower()
        if "constructive" in cat_lower:
            cat_class = "cat-constructive"
        elif "math" in cat_lower or "number" in cat_lower:
            cat_class = "cat-math"
        elif "binary" in cat_lower or "pointer" in cat_lower:
            cat_class = "cat-binary"
        elif "advanced" in cat_lower or "mixed" in cat_lower:
            cat_class = "cat-advanced"
        else:
            cat_class = "cat-other"

        # Determine status class for styling
        if status_raw == "First-Go Success":
            status_class = "status-firstgo"
        elif status_raw == "Multi-Try AC":
            status_class = "status-multi"
        else:
            status_class = "status-unsolved"

        rows_html += f'''<tr data-status="{status_raw.lower()}">
<td><span class="pid">{p_id}</span></td>
<td class="pname"><a href="{cf_link}" target="_blank">{p["name"]}</a></td>
<td><span class="cat-badge {cat_class}">{p["cat"]}</span></td>
<td><span class="status-badge {status_class}"><span class="status-dot"></span>{status_raw}</span></td>
<td class="attempts">{attempts_display}</td>
<td class="date-cell">{date_display}</td>
</tr>\n'''

    # Read template and replace markers
    template_path = os.path.join(SCRIPT_DIR, "_template.html")
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    html_content = html_content.replace("__SOLVED_COUNT__", str(solved_count))
    html_content = html_content.replace("__TOTAL_COUNT__", str(len(PROBLEMS_LIST)))
    html_content = html_content.replace("__FIRST_GO_COUNT__", str(first_go_count))
    html_content = html_content.replace("__RATE__", f"{rate:.1f}")
    html_content = html_content.replace("__PROGRESS_PERCENT__", f"{progress_percent:.1f}")
    html_content = html_content.replace("__HANDLE__", handle)
    html_content = html_content.replace("__LAST_SYNC__", last_sync)
    html_content = html_content.replace("__TABLE_ROWS__", rows_html)

    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(html_content)
def sync_codeforces(handle):
    print(f"\n[Sync] Connecting to Codeforces API for handle: '{handle}'...")
    url = f"https://codeforces.com/api/user.status?handle={handle}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            if res_data.get("status") == "OK":
                submissions = res_data.get("result", [])
                print(f"[Success] Successfully fetched {len(submissions)} submissions.")
                return submissions
            else:
                print(f"[Error] API returned status: {res_data.get('status')}")
    except urllib.error.HTTPError as e:
        if e.code == 400:
            print(f"[Error] User handle '{handle}' not found on Codeforces.")
        else:
            print(f"[Error] HTTP Error connecting to Codeforces: {e}")
    except Exception as e:
        print(f"[Error] Network error: {e}")
    return None

def update_data_from_submissions(problems_data, submissions):
    submissions_sorted = sorted(submissions, key=lambda x: x.get("creationTimeSeconds", 0))
    
    # Track submission history for each target problem
    history = {}
    for sub in submissions_sorted:
        prob = sub.get("problem", {})
        contest_id = prob.get("contestId")
        index = prob.get("index")
        if not contest_id or not index:
            continue
        p_key = f"{contest_id}{index}"
        
        # Only process if this is in our tracker problems list
        if p_key not in problems_data:
            continue
            
        if p_key not in history:
            history[p_key] = []
        history[p_key].append(sub)
        
    # Process history to calculate status and attempts
    for p_key, subs in history.items():
        attempts = 0
        ac_found = False
        ac_time = ""
        for sub in subs:
            attempts += 1
            if sub.get("verdict") == "OK":
                ac_found = True
                ts = sub.get("creationTimeSeconds")
                if ts:
                    ac_time = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
                break
                
        if ac_found:
            status = "First-Go Success" if attempts == 1 else "Multi-Try AC"
            problems_data[p_key] = {
                "status": status,
                "attempts": attempts,
                "date": ac_time
            }
        else:
            problems_data[p_key] = {
                "status": "Unsolved",
                "attempts": attempts,
                "date": ""
            }

class DashboardRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        import traceback
        try:
            if self.path == "/api/sync":
                # Automatically sync strangerr01 from the API
                submissions = sync_codeforces("strangerr01")
                if submissions is not None:
                    data = load_data()
                    update_data_from_submissions(data["problems"], submissions)
                    data["last_sync"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    save_data(data)
                    generate_html(data)
                    
                    solved = sum(1 for p in data["problems"].values() if p["status"] != "Unsolved")
                    first_go = sum(1 for p in data["problems"].values() if p["status"] == "First-Go Success")
                    rate = (first_go / solved * 100) if solved > 0 else 0.0
                    
                    response = {
                        "status": "success",
                        "solved": solved,
                        "first_go": first_go,
                        "rate": f"{rate:.1f}",
                        "last_sync": data["last_sync"]
                    }
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps(response).encode("utf-8"))
                    print(f"[Sync] Done: {solved} solved, {first_go} first-go")
                else:
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "error", "message": "Failed to connect to Codeforces API"}).encode("utf-8"))
            elif self.path == "/" or self.path == "/index.html" or self.path == "/icpc_progress_dashboard.html":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                with open(HTML_FILE, "r", encoding="utf-8") as f:
                    self.wfile.write(f.read().encode("utf-8"))
            else:
                super().do_GET()
        except Exception as e:
            traceback.print_exc()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode("utf-8"))

def main():
    global DATA_FILE, HTML_FILE
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_FILE = os.path.join(SCRIPT_DIR, "tracker_data.json")
    HTML_FILE = os.path.join(SCRIPT_DIR, "icpc_progress_dashboard.html")
    os.chdir(SCRIPT_DIR)

    data = load_data()
    generate_html(data)
    
    server_address = ('0.0.0.0', PORT)
    
    # Start the server and automatically open the dashboard in browser (local only)
    import time
    is_cloud = "PORT" in os.environ or "RENDER" in os.environ
    if not is_cloud:
        def open_browser():
            time.sleep(0.8)
            webbrowser.open(f"http://127.0.0.1:{PORT}/")
            
        threading.Thread(target=open_browser, daemon=True).start()
    
    # Bind and activate manually to set allow_reuse_address before socket binding
    httpd = http.server.HTTPServer(server_address, DashboardRequestHandler, bind_and_activate=False)
    httpd.allow_reuse_address = True
    try:
        httpd.server_bind()
        httpd.server_activate()
    except OSError as e:
        print(f"\n[Error] Failed to start server: {e}")
        print(f"[Error] Port {PORT} is already in use. Please close any other running instances of this script and try again.\n")
        return
    print("=============================================")
    print("   ICPC 1500 RATING SPRINT TRACKER SERVER    ")
    print("=============================================")
    print(f"Local server running at: http://127.0.0.1:{PORT}/")
    print("Opening dashboard in your web browser...")
    print("Press Ctrl+C to stop the server.")
    print("---------------------------------------------")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server. Happy coding!")

if __name__ == "__main__":
    main()