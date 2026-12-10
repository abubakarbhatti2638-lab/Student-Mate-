import os, sqlite3, json, urllib.request, urllib.error
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from dotenv import load_dotenv
load_dotenv()
app=Flask(__name__)
app.secret_key=os.getenv("SECRET_KEY","studentmate-local-key")
DB=os.path.join(app.root_path,"studentmate.db")

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, subject TEXT DEFAULT 'General', due_date TEXT, priority TEXT DEFAULT 'Medium', done INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, title TEXT NOT NULL, subject TEXT DEFAULT 'General', content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS timetable(id INTEGER PRIMARY KEY, day TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, subject TEXT NOT NULL, room TEXT DEFAULT '');
        """)
        if c.execute("SELECT COUNT(*) FROM timetable").fetchone()[0]==0:
            c.executemany("INSERT INTO timetable(day,start_time,end_time,subject,room) VALUES(?,?,?,?,?)",[
                ("Monday","09:00","10:00","Programming","Lab 1"),("Monday","10:15","11:15","Mathematics","Room 2"),
                ("Tuesday","09:00","10:00","Database Systems","Room 4"),("Wednesday","11:00","12:00","English","Room 3")])

@app.context_processor
def common():
    return {"today_label":date.today().strftime("%A, %d %B %Y")}

@app.get("/")
def home():
    with connect() as c:
        tasks=c.execute("SELECT * FROM tasks ORDER BY done,due_date IS NULL,due_date LIMIT 5").fetchall()
        counts=(c.execute("SELECT COUNT(*) FROM tasks WHERE done=0").fetchone()[0],
                c.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
                c.execute("SELECT COUNT(*) FROM timetable").fetchone()[0])
    return render_template("index.html",tasks=tasks,counts=counts)

@app.route("/tasks",methods=["GET","POST"])
def tasks():
    if request.method=="POST":
        title=request.form.get("title","").strip()
        if title:
            with connect() as c:
                c.execute("INSERT INTO tasks(title,subject,due_date,priority) VALUES(?,?,?,?)",
                          (title,request.form.get("subject","General").strip() or "General",request.form.get("due_date") or None,request.form.get("priority","Medium")))
            flash("Task added.","success")
        else: flash("Enter a task title.","error")
        return redirect(url_for("tasks"))
    with connect() as c: rows=c.execute("SELECT * FROM tasks ORDER BY done,due_date IS NULL,due_date,id DESC").fetchall()
    return render_template("tasks.html",tasks=rows)

@app.post("/tasks/<int:i>/toggle")
def toggle_task(i):
    with connect() as c: c.execute("UPDATE tasks SET done=1-done WHERE id=?",(i,))
    return redirect(url_for("tasks"))

@app.post("/tasks/<int:i>/delete")
def delete_task(i):
    with connect() as c: c.execute("DELETE FROM tasks WHERE id=?",(i,))
    return redirect(url_for("tasks"))

@app.route("/notes",methods=["GET","POST"])
def notes():
    if request.method=="POST":
        title=request.form.get("title","").strip(); body=request.form.get("content","").strip()
        if title and body:
            with connect() as c: c.execute("INSERT INTO notes(title,subject,content) VALUES(?,?,?)",(title,request.form.get("subject","General").strip() or "General",body))
            flash("Note saved.","success")
        else: flash("Enter a title and note content.","error")
        return redirect(url_for("notes"))
    with connect() as c: rows=c.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    return render_template("notes.html",notes=rows)

@app.post("/notes/<int:i>/delete")
def delete_note(i):
    with connect() as c: c.execute("DELETE FROM notes WHERE id=?",(i,))
    return redirect(url_for("notes"))

@app.route("/timetable",methods=["GET","POST"])
def timetable():
    days=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    if request.method=="POST":
        day=request.form.get("day"); start=request.form.get("start_time"); end=request.form.get("end_time"); subject=request.form.get("subject","").strip()
        if day in days and start and end and subject:
            with connect() as c: c.execute("INSERT INTO timetable(day,start_time,end_time,subject,room) VALUES(?,?,?,?,?)",(day,start,end,subject,request.form.get("room","").strip()))
            flash("Class added.","success")
        else: flash("Complete all required class details.","error")
        return redirect(url_for("timetable"))
    with connect() as c: rows=c.execute("SELECT * FROM timetable ORDER BY CASE day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END,start_time").fetchall()
    return render_template("timetable.html",classes=rows,days=days)

@app.post("/timetable/<int:i>/delete")
def delete_class(i):
    with connect() as c: c.execute("DELETE FROM timetable WHERE id=?",(i,))
    return redirect(url_for("timetable"))

@app.route("/gpa",methods=["GET","POST"])
def gpa():
    result=None
    if request.method=="POST":
        try:
            cr=[float(x) for x in request.form.getlist("credits[]")]
            gp=[float(x) for x in request.form.getlist("points[]")]
            if not cr or len(cr)!=len(gp) or any(x<=0 for x in cr) or any(x<0 or x>4 for x in gp): raise ValueError
            result=sum(a*b for a,b in zip(cr,gp))/sum(cr)
        except ValueError: flash("Use positive credit hours and grade points from 0 to 4.","error")
    return render_template("gpa.html",result=result)

def fallback(q):
    q=q.lower()
    if any(x in q for x in ["plan","routine","schedule"]): return "Try a 25-minute focused study session, take a 5-minute break, then practise a few questions. Add deadlines to your Task Planner."
    if any(x in q for x in ["python","flask","programming","code"]): return "For programming: understand the problem, write the steps in plain language, code one small part, then test it with a simple input."
    if any(x in q for x in ["exam","test","revision"]): return "List your exam topics, start with difficult ones, revise in short sessions and practise questions without looking at your notes."
    if any(x in q for x in ["note","summary"]): return "A useful note includes a heading, key definitions, short bullet points, one example and a few review questions."
    return "I can help with study planning, programming concepts, exam revision and note-taking. Ask a specific question. Add a Gemini API key for AI-powered replies."

@app.post("/api/assistant")
def assistant():
    q=((request.get_json(silent=True) or {}).get("message") or "").strip()
    if not q: return jsonify(answer="Please type a question."),400
    key=os.getenv("GEMINI_API_KEY","").strip()
    if key:
        model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
        prompt="You are StudentMate, a friendly study assistant. Explain in simple language with clear steps. Help students learn. Question: "+q
        data=json.dumps({"contents":[{"parts":[{"text":prompt}]}]}).encode()
        req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",data=data,headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=25) as r: payload=json.loads(r.read().decode())
            return jsonify(answer=payload["candidates"][0]["content"]["parts"][0]["text"],mode="Gemini AI")
        except Exception:
            return jsonify(answer=fallback(q),mode="Built-in helper (AI service unavailable)")
    return jsonify(answer=fallback(q),mode="Built-in study helper")

@app.errorhandler(404)
def missing(_): return render_template("404.html"),404

init_db()
if __name__=="__main__": app.run(debug=True)
