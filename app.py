import streamlit as st
import sqlite3, json, random, math
from datetime import date, datetime, timedelta
from pathlib import Path
import pandas as pd

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "data" / "studywise.db"
DB_PATH.parent.mkdir(exist_ok=True)

st.set_page_config(page_title="StudyWise AI | Smart Learning OS", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")

# -------------------- DESIGN SYSTEM --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background: radial-gradient(circle at 10% 0%, #18294c 0, #0b1220 38%, #080d18 100%); color:#eef3ff;}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#101c34 0%,#0c1425 100%); border-right:1px solid #243653;}
[data-testid="stSidebar"] * {color:#e9efff;}
h1,h2,h3 {font-family:'Manrope',sans-serif; letter-spacing:-.035em; color:#f4f7ff;}
p, label, .stMarkdown {color:#d5def1;}
.hero {padding:28px 30px; border:1px solid #2b4265; border-radius:22px; background:linear-gradient(120deg,rgba(43,91,160,.48),rgba(105,67,190,.32) 55%,rgba(18,151,153,.22)); box-shadow:0 18px 55px rgba(0,0,0,.22); margin-bottom:22px;}
.hero-kicker {color:#8ce7e1; text-transform:uppercase; letter-spacing:.16em; font-size:11px; font-weight:800;}
.hero h1 {font-size:36px; margin:7px 0 4px;}
.hero p {font-size:14px; color:#d3def4; margin:0;}
.panel {background:linear-gradient(145deg,rgba(25,41,68,.92),rgba(15,27,47,.95)); border:1px solid #2a3d5c; border-radius:17px; padding:18px 20px; box-shadow:0 10px 30px rgba(0,0,0,.13);}
.metric {background:linear-gradient(145deg,#172b49,#142039); border:1px solid #2c4568; border-radius:16px; padding:17px 18px; min-height:112px;}
.metric-label {font-size:11px; color:#9fb3d2; text-transform:uppercase; letter-spacing:.12em; font-weight:700;}
.metric-value {font-family:'Manrope'; font-size:28px; font-weight:800; color:#fff; margin-top:5px;}
.metric-note {font-size:11px; color:#8de0d6; margin-top:2px;}
.tag {display:inline-block; border:1px solid #365578; background:#1c3454; color:#bfe7ff; border-radius:30px; padding:4px 10px; font-size:11px; margin:2px;}
.small-muted {color:#9aacc8;font-size:12px;}
div.stButton > button {border-radius:10px; border:1px solid #4968a0; background:linear-gradient(100deg,#386bd8,#7754ce); color:white; font-weight:700; padding:.55rem 1rem;}
div.stButton > button:hover {border-color:#9cc9ff; color:white; box-shadow:0 0 20px #4168a455;}
.stTextInput input,.stNumberInput input,.stDateInput input,.stSelectbox div[data-baseweb="select"],.stTextArea textarea {background:#101d32!important;color:#edf4ff!important;border:1px solid #334967!important;border-radius:10px!important;}
[data-testid="stDataFrame"] {border:1px solid #2a3d5c;border-radius:12px;overflow:hidden;}
hr {border-color:#263954;}
div[data-testid="stProgressBar"] > div > div {background:linear-gradient(90deg,#27c7b8,#7185ff);}
</style>
""", unsafe_allow_html=True)

# -------------------- DATABASE --------------------
def db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS profile(id INTEGER PRIMARY KEY CHECK(id=1), name TEXT, goal TEXT, daily_hours REAL, exam_date TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, difficulty INTEGER DEFAULT 3, importance INTEGER DEFAULT 3, target REAL DEFAULT 80)""")
        c.execute("""CREATE TABLE IF NOT EXISTS topics(id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER, name TEXT, status TEXT DEFAULT 'Not started', confidence INTEGER DEFAULT 2, due_date TEXT, FOREIGN KEY(subject_id) REFERENCES subjects(id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, subject_id INTEGER, due_date TEXT, minutes INTEGER, priority INTEGER, status TEXT DEFAULT 'Pending')""")
        c.execute("""CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER, topic TEXT, minutes INTEGER, session_date TEXT, quality INTEGER)""")
        c.execute("""CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER, title TEXT, score REAL, max_score REAL, assessment_date TEXT)""")
        if not c.execute("SELECT id FROM profile WHERE id=1").fetchone():
            c.execute("INSERT INTO profile(id,name,goal,daily_hours,exam_date) VALUES(1,'Student','Improve academic performance',3,?)", ((date.today()+timedelta(days=60)).isoformat(),))
        c.commit()

init_db()

def q(sql, params=()):
    with db() as c:
        return pd.read_sql_query(sql, c, params=params)

def execute(sql, params=()):
    with db() as c:
        cur=c.execute(sql,params); c.commit(); return cur.lastrowid

def profile():
    return q("SELECT * FROM profile WHERE id=1").iloc[0].to_dict()

def subject_rows():
    return q("SELECT * FROM subjects ORDER BY name")

def subject_name(sid):
    x=q("SELECT name FROM subjects WHERE id=?",(int(sid),))
    return x.iloc[0,0] if len(x) else "Unknown"

def metric(label,value,note=""):
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)

def hero(kicker,title,subtitle):
    st.markdown(f'<div class="hero"><div class="hero-kicker">{kicker}</div><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)

def get_planner():
    subs=subject_rows()
    if subs.empty: return pd.DataFrame()
    topics=q("SELECT * FROM topics")
    tasks=q("SELECT * FROM tasks WHERE status='Pending'")
    rows=[]
    today=date.today()
    for _,s in subs.iterrows():
        ts=topics[topics.subject_id==s.id] if not topics.empty else pd.DataFrame()
        total=len(ts); done=len(ts[ts.status=="Completed"]) if total else 0
        avg_conf=float(ts.confidence.mean()) if total else 2
        pending=total-done
        assessments=q("SELECT score,max_score FROM assessments WHERE subject_id=?",(int(s.id),))
        avg_score=(assessments.score.sum()/assessments.max_score.sum()*100) if len(assessments) and assessments.max_score.sum() else 55
        exam_due=ts.due_date.dropna().tolist() if total and "due_date" in ts else []
        days=30
        if exam_due:
            try: days=max(1,(date.fromisoformat(min(exam_due))-today).days)
            except: pass
        urgency=max(1, min(5, 6-days/14))
        # Explainable decision score: weakness + difficulty + importance + urgency + unfinished syllabus
        weakness=6-avg_conf
        backlog=min(5,pending/2)
        score=(weakness*0.28+s.difficulty*0.22+s.importance*0.20+urgency*0.15+backlog*0.15)
        rows.append({"Subject":s["name"],"Priority score":round(score,2),"Difficulty":int(s.difficulty),"Importance":int(s.importance),"Topics left":pending,"Confidence":round(avg_conf,1),"Recent score %":round(avg_score,1),"Suggested minutes":int(30+score*12),"Reason":"Weak confidence" if avg_conf<2.5 else ("High difficulty" if s.difficulty>=4 else "Balanced revision")})
    return pd.DataFrame(rows).sort_values("Priority score",ascending=False)

def create_plan(hours):
    priorities=get_planner()
    if priorities.empty: return []
    total=int(hours*60)
    # reserve 10% for breaks/review; weighted distribution
    usable=max(30,int(total*.9))
    weights=priorities["Priority score"].clip(lower=.5)
    alloc=(weights/weights.sum()*usable).round().astype(int)
    plan=[]
    for i,row in priorities.iterrows():
        mins=max(15,int(alloc.loc[i]))
        plan.append((row["Subject"],mins,row["Reason"]))
    return plan

# -------------------- SIDEBAR --------------------
p=profile()
with st.sidebar:
    st.markdown("## 🎓 StudyWise **AI**")
    st.caption("YOUR PERSONAL LEARNING OPERATING SYSTEM")
    st.markdown(f'<div class="panel"><div class="small-muted">WELCOME BACK</div><div style="font-size:20px;font-weight:800">{p["name"]}</div><div class="small-muted">{p["goal"]}</div></div>',unsafe_allow_html=True)
    page=st.radio("WORKSPACE",["Overview","AI Study Planner","Subjects & Topics","Tasks & Focus Log","Assessments & Insights","AI Learning Coach","Settings"],label_visibility="visible")
    st.markdown("---")
    st.markdown('<span class="tag">● Offline-first</span> <span class="tag">Decision engine v1</span>',unsafe_allow_html=True)
    st.caption("Your data is stored locally in data/studywise.db")

# -------------------- OVERVIEW --------------------
if page=="Overview":
    hero("STUDENT INTELLIGENCE DASHBOARD","Study smarter. Improve faster.","An adaptive workspace that turns your syllabus, study habits and assessment results into a practical learning plan.")
    subjects=subject_rows()
    topics=q("SELECT * FROM topics")
    tasks=q("SELECT * FROM tasks")
    sessions=q("SELECT * FROM sessions")
    assessments=q("SELECT * FROM assessments")
    total_topics=len(topics); done_topics=len(topics[topics.status=="Completed"]) if total_topics else 0
    completion=done_topics/total_topics*100 if total_topics else 0
    pending_tasks=len(tasks[tasks.status=="Pending"]) if len(tasks) else 0
    study_mins=int(sessions.minutes.sum()) if len(sessions) else 0
    avg_score=(assessments.score.sum()/assessments.max_score.sum()*100) if len(assessments) and assessments.max_score.sum() else 0
    c=st.columns(4)
    with c[0]: metric("Syllabus completion",f"{completion:.0f}%",f"{done_topics}/{total_topics} topics completed")
    with c[1]: metric("Study time",f"{study_mins//60}h {study_mins%60}m","Total logged focus time")
    with c[2]: metric("Pending tasks",pending_tasks,"Tasks still to complete")
    with c[3]: metric("Assessment average",f"{avg_score:.1f}%" if len(assessments) else "—","Based on recorded assessments")
    st.markdown("### Your learning pulse")
    a,b=st.columns([1.35,1])
    with a:
        st.markdown('<div class="panel">',unsafe_allow_html=True)
        st.markdown("**Syllabus mastery**")
        st.progress(completion/100)
        st.caption("Complete topics and update confidence to improve the planner's recommendations.")
        if not subjects.empty:
            st.markdown("**Subject workload**")
            chart=get_planner()
            if not chart.empty: st.bar_chart(chart.set_index("Subject")[["Priority score"]],height=210)
        else:
            st.info("Add your subjects to activate your learning dashboard.")
        st.markdown('</div>',unsafe_allow_html=True)
    with b:
        st.markdown('<div class="panel">',unsafe_allow_html=True)
        st.markdown("**Today's recommended actions**")
        if not subjects.empty:
            for sub,mins,reason in create_plan(p["daily_hours"])[:4]:
                st.markdown(f"**{sub}** · {mins} min")
                st.caption(reason)
        else: st.write("Start by adding your subjects and syllabus topics.")
        st.markdown("---")
        exam=date.fromisoformat(p["exam_date"]) if p.get("exam_date") else date.today()
        days=(exam-date.today()).days
        st.markdown(f"**Exam countdown**  \n<span style='font-size:30px;font-weight:800;color:#8de0d6'>{max(0,days)}</span> days remaining",unsafe_allow_html=True)
        st.markdown('</div>',unsafe_allow_html=True)
    st.markdown("### Recent study activity")
    if len(sessions):
        recent=sessions.sort_values("session_date",ascending=False).head(6)
        recent["Subject"]=recent.subject_id.apply(subject_name)
        st.dataframe(recent[["session_date","Subject","topic","minutes","quality"]].rename(columns={"session_date":"Date","topic":"Topic","minutes":"Minutes","quality":"Focus quality"}),use_container_width=True,hide_index=True)
    else: st.info("No study sessions yet. Log your first session in Tasks & Focus Log.")

# -------------------- AI PLANNER --------------------
elif page=="AI Study Planner":
    hero("ADAPTIVE DECISION ENGINE","Your next best study move.","The planner ranks subjects using transparent signals: confidence gaps, difficulty, importance, syllabus backlog and urgency.")
    subs=subject_rows()
    if subs.empty:
        st.warning("Add at least one subject in Subjects & Topics to generate your plan.")
    else:
        st.markdown("### Priority intelligence")
        df=get_planner()
        st.dataframe(df,use_container_width=True,hide_index=True)
        c1,c2=st.columns(2)
        with c1:
            hours=st.slider("Available study time today (hours)",1.0,12.0,float(p["daily_hours"]),.5)
            if st.button("Generate adaptive plan",use_container_width=True):
                st.session_state["today_plan"]=create_plan(hours)
        with c2:
            st.markdown('<div class="panel"><b>How the agent decides</b><p class="small-muted">Priority = 28% confidence gap + 22% difficulty + 20% importance + 15% urgency + 15% unfinished topics. Each factor is normalized to a 1–5 scale.</p><span class="tag">Explainable AI</span><span class="tag">Rule-based agent</span></div>',unsafe_allow_html=True)
        plan=st.session_state.get("today_plan",create_plan(p["daily_hours"]))
        st.markdown("### Today's focus blocks")
        if plan:
            for idx,(subject,mins,reason) in enumerate(plan):
                st.markdown(f'<div class="panel" style="margin-bottom:10px"><div style="display:flex;justify-content:space-between"><b>{idx+1:02d} · {subject}</b><span class="tag">{mins} min</span></div><div class="small-muted">{reason} · Suggested short break after this block</div></div>',unsafe_allow_html=True)
            st.caption("This is a suggested allocation. Log completed sessions to help the agent adapt future recommendations.")
        if st.button("Refresh priorities"): st.rerun()

# -------------------- SUBJECTS --------------------
elif page=="Subjects & Topics":
    hero("KNOW YOUR SYLLABUS","Subjects & topic mastery.","Build your syllabus map. Update completion and confidence so the decision engine can identify weak areas.")
    left,right=st.columns([.9,1.3])
    with left:
        st.markdown("### Add a subject")
        with st.form("add_subject"):
            name=st.text_input("Subject name")
            diff=st.slider("Difficulty",1,5,3)
            importance=st.slider("Exam importance",1,5,3)
            target=st.number_input("Target score (%)",0.0,100.0,80.0)
            ok=st.form_submit_button("＋ Add subject")
            if ok and name.strip():
                try: execute("INSERT INTO subjects(name,difficulty,importance,target) VALUES(?,?,?,?)",(name.strip(),diff,importance,target)); st.success("Subject added."); st.rerun()
                except sqlite3.IntegrityError: st.error("That subject already exists.")
        st.markdown("### Add a topic")
        subs=subject_rows()
        if len(subs):
            with st.form("add_topic"):
                sid=st.selectbox("Subject",subs.id.tolist(),format_func=lambda x:subject_name(x))
                topic=st.text_input("Topic / unit name")
                due=st.date_input("Target completion date",date.today()+timedelta(days=7))
                conf=st.slider("Current confidence",1,5,2)
                ok=st.form_submit_button("＋ Add topic")
                if ok and topic.strip():
                    execute("INSERT INTO topics(subject_id,name,confidence,due_date) VALUES(?,?,?,?)",(int(sid),topic.strip(),conf,due.isoformat())); st.success("Topic added."); st.rerun()
        else: st.info("Add a subject first.")
    with right:
        st.markdown("### Syllabus control centre")
        topics=q("SELECT topics.*,subjects.name AS subject FROM topics JOIN subjects ON subjects.id=topics.subject_id ORDER BY subjects.name,topics.name")
        if len(topics):
            for _,t in topics.iterrows():
                with st.expander(f"{t['subject']}  ·  {t['name']}  ·  {t['status']}"):
                    new_status=st.selectbox("Status",["Not started","In progress","Completed"],index=["Not started","In progress","Completed"].index(t["status"]),key=f"status{t['id']}")
                    new_conf=st.slider("Confidence (1 = weak, 5 = strong)",1,5,int(t["confidence"]),key=f"conf{t['id']}")
                    if st.button("Save topic update",key=f"save{t['id']}"):
                        execute("UPDATE topics SET status=?,confidence=? WHERE id=?",(new_status,new_conf,int(t["id"]))); st.success("Updated."); st.rerun()
                    if st.button("Delete topic",key=f"del{t['id']}"):
                        execute("DELETE FROM topics WHERE id=?",(int(t["id"]),)); st.rerun()
        else: st.info("Your topics will appear here after you add them.")

# -------------------- TASKS & FOCUS --------------------
elif page=="Tasks & Focus Log":
    hero("EXECUTION WORKSPACE","Turn plans into progress.","Create deadlines, track completion and record focused study sessions. Your history stays saved between app restarts.")
    subs=subject_rows()
    if len(subs):
        a,b=st.columns(2)
        with a:
            st.markdown("### Create a task")
            with st.form("taskform"):
                title=st.text_input("Task title")
                sid=st.selectbox("Subject",subs.id.tolist(),format_func=lambda x:subject_name(x))
                due=st.date_input("Deadline",date.today()+timedelta(days=2))
                mins=st.number_input("Estimated minutes",15,600,45,15)
                priority=st.slider("Importance",1,5,3)
                if st.form_submit_button("Add task") and title.strip():
                    execute("INSERT INTO tasks(title,subject_id,due_date,minutes,priority) VALUES(?,?,?,?,?)",(title.strip(),int(sid),due.isoformat(),int(mins),priority)); st.success("Task saved."); st.rerun()
        with b:
            st.markdown("### Log a focus session")
            with st.form("sessionform"):
                sid2=st.selectbox("Studied subject",subs.id.tolist(),format_func=lambda x:subject_name(x),key="session_subject")
                topic=st.text_input("Topic studied")
                duration=st.number_input("Focused minutes",5,600,25,5)
                quality=st.slider("Focus quality",1,5,4)
                if st.form_submit_button("Save study session"):
                    execute("INSERT INTO sessions(subject_id,topic,minutes,session_date,quality) VALUES(?,?,?,?,?)",(int(sid2),topic,int(duration),date.today().isoformat(),quality)); st.success("Session logged."); st.rerun()
    else: st.info("Add a subject first.")
    st.markdown("### Task board")
    tasks=q("SELECT tasks.*,subjects.name AS subject FROM tasks LEFT JOIN subjects ON subjects.id=tasks.subject_id ORDER BY CASE status WHEN 'Pending' THEN 0 ELSE 1 END,due_date")
    if len(tasks):
        for _,t in tasks.iterrows():
            c1,c2,c3=st.columns([3,1,1])
            c1.markdown(f"**{t['title']}**  \n<span class='small-muted'>{t['subject']} · Due {t['due_date']} · {t['minutes']} min</span>",unsafe_allow_html=True)
            c2.write(t["status"])
            if t["status"]=="Pending" and c3.button("Complete",key=f"task{t['id']}"):
                execute("UPDATE tasks SET status='Completed' WHERE id=?",(int(t["id"]),)); st.rerun()
    else: st.caption("No tasks created yet.")

# -------------------- ASSESSMENTS --------------------
elif page=="Assessments & Insights":
    hero("PERFORMANCE INTELLIGENCE","Measure progress, not just hours.","Record assessments to see subject-level performance trends and identify where revision may have the greatest impact.")
    subs=subject_rows()
    if len(subs):
        with st.form("assessmentform"):
            c1,c2,c3=st.columns(3)
            sid=c1.selectbox("Subject",subs.id.tolist(),format_func=lambda x:subject_name(x))
            title=c2.text_input("Assessment name",placeholder="Unit test 1")
            score=c3.number_input("Score obtained",0.0,1000.0,65.0)
            maxscore=c3.number_input("Maximum score",1.0,1000.0,100.0)
            d=st.date_input("Assessment date",date.today())
            if st.form_submit_button("Save assessment"):
                if score<=maxscore and title.strip():
                    execute("INSERT INTO assessments(subject_id,title,score,max_score,assessment_date) VALUES(?,?,?,?,?)",(int(sid),title,score,maxscore,d.isoformat())); st.success("Assessment recorded."); st.rerun()
                else: st.error("Check the title and ensure score does not exceed maximum.")
    assessments=q("SELECT assessments.*,subjects.name AS subject FROM assessments JOIN subjects ON subjects.id=assessments.subject_id ORDER BY assessment_date")
    if len(assessments):
        assessments["Percentage"]=(assessments.score/assessments.max_score*100).round(1)
        st.markdown("### Assessment history")
        st.dataframe(assessments[["assessment_date","subject","title","score","max_score","Percentage"]].rename(columns={"assessment_date":"Date","subject":"Subject","title":"Assessment","score":"Score","max_score":"Out of"}),use_container_width=True,hide_index=True)
        st.markdown("### Performance trend")
        st.line_chart(assessments.set_index("assessment_date")[["Percentage"]],height=260)
        st.markdown("### Subject-level average")
        by=assessments.groupby("subject").apply(lambda x:100*x.score.sum()/x.max_score.sum()).round(1).rename("Average %")
        st.bar_chart(by)
        st.caption("Prediction note: this release reports observed assessment performance. It does not claim a trained machine-learning prediction model.")
    else: st.info("Add assessment results to activate performance analytics.")

# -------------------- COACH --------------------
elif page=="AI Learning Coach":
    hero("AI LEARNING COACH","A practical coach for your next move.","Ask about your study priorities, weak topics or how to structure your day. The coach uses your saved StudyWise data and transparent rules — no external API required.")
    prompt=st.text_area("What would you like help with?",placeholder="Example: Which subject should I study first? How can I improve my weak topics?")
    if st.button("Ask StudyWise Coach",use_container_width=True):
        low=prompt.lower()
        priorities=get_planner()
        topics=q("SELECT topics.*,subjects.name AS subject FROM topics JOIN subjects ON subjects.id=topics.subject_id")
        if not len(subject_rows()):
            answer="Start by adding your subjects and syllabus topics. Then I can rank your workload."
        elif any(w in low for w in ["first","priority","priorit","today","study now"]):
            answer="Your highest-priority subject is **"+str(priorities.iloc[0]["Subject"])+"**. The current priority score is "+str(priorities.iloc[0]["Priority score"])+". Reason: "+str(priorities.iloc[0]["Reason"])+". Start with a 25–40 minute focused block, then log the session."
        elif any(w in low for w in ["weak","confidence","improve"]):
            weak=topics[topics.confidence<=2].sort_values("confidence") if len(topics) else topics
            answer=("Your lowest-confidence topics are: "+", ".join((weak.subject+" — "+weak.name).tolist()[:5])+". Revisit one topic, solve practice questions, and update confidence after checking your understanding.") if len(weak) else "No topics are currently marked with low confidence. Add topics and rate confidence honestly to identify learning gaps."
        elif any(w in low for w in ["plan","schedule","timetable"]):
            plan=create_plan(p["daily_hours"])
            answer="Based on your saved daily study availability, try this plan: "+("; ".join([f"{s}: {m} minutes ({r})" for s,m,r in plan]) if plan else "Add subjects to generate a plan.")+". Keep short breaks between blocks."
        elif any(w in low for w in ["score","mark","performance","exam"]):
            a=q("SELECT score,max_score FROM assessments")
            avg=100*a.score.sum()/a.max_score.sum() if len(a) and a.max_score.sum() else None
            answer=f"Your recorded assessment average is {avg:.1f}%." if avg is not None else "No assessment results are saved yet. Record your test scores to see performance insights."
        else:
            answer="I can help with priorities, weak topics, a daily timetable and recorded performance. Try asking: 'Which subject should I study first?'"
        st.markdown(f'<div class="panel"><div class="tag">STUDYWISE RESPONSE</div><p style="font-size:16px;line-height:1.7">{answer}</p></div>',unsafe_allow_html=True)
    st.markdown("### Quick prompts")
    st.caption("Which subject should I study first? · Show my weak topics · Make my timetable · How am I performing?")

# -------------------- SETTINGS --------------------
elif page=="Settings":
    hero("PERSONALIZATION","Set up your learning profile.","Your study preferences influence the daily plan. The database is stored locally on this computer.")
    with st.form("profileform"):
        name=st.text_input("Your name",p["name"])
        goal=st.text_input("Learning goal",p["goal"])
        hours=st.slider("Daily study availability (hours)",1.0,12.0,float(p["daily_hours"]),.5)
        try: exam=date.fromisoformat(p["exam_date"])
        except: exam=date.today()+timedelta(days=60)
        exam_date=st.date_input("Next exam date",exam)
        if st.form_submit_button("Save profile"):
            execute("UPDATE profile SET name=?,goal=?,daily_hours=?,exam_date=? WHERE id=1",(name,goal,hours,exam_date.isoformat()))
            st.success("Profile saved."); st.rerun()
    st.markdown("### Data management")
    st.markdown('<div class="panel"><b>Local-first storage</b><p class="small-muted">StudyWise stores profile, subjects, topics, tasks, sessions and assessments in <code>data/studywise.db</code>. Keep a copy of this file to back up your progress.</p></div>',unsafe_allow_html=True)
    if st.button("Download my study data (CSV)"):
        all_data={"subjects":subject_rows(),"topics":q("SELECT * FROM topics"),"tasks":q("SELECT * FROM tasks"),"sessions":q("SELECT * FROM sessions"),"assessments":q("SELECT * FROM assessments")}
        import io, zipfile as zf
        buf=io.BytesIO()
        with zf.ZipFile(buf,"w") as z:
            for key,frame in all_data.items(): z.writestr(key+".csv",frame.to_csv(index=False))
        st.download_button("Download data backup",buf.getvalue(),file_name="studywise_data_backup.zip",mime="application/zip")
