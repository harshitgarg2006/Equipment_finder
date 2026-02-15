import pandas as pd
import requests
from io import StringIO
from flask import Flask, request
from models import db, Resource, Dependency, Request, Approval
from models import Equipment, Queue
from flask import render_template

SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQlkNc23YxgJiHPVO7Dp4b8ZOrSS-lt2S8eCeQKwuKokojHhk0_Bz83hs5kIkkelJ7G8nrV2H92BlsH/pub?output=csv"
def load_equipment():
    r = requests.get(SHEET_URL)
    data = pd.read_csv(StringIO(r.text))
    return data

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///flowunlock.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

from flask import redirect

@app.route("/")
def home():
    return redirect("/search")


# ADD THIS BELOW HOME ROUTE
@app.route("/request/<int:resource_id>")
def create_request(resource_id):
    new_request = Request(resource_id=resource_id, status="PENDING")
    db.session.add(new_request)
    db.session.commit()

    deps = Dependency.query.filter_by(resource_id=resource_id).all()

    for dep in deps:
        approval = Approval(request_id=new_request.id, role=dep.role, approved=False)
        db.session.add(approval)

    db.session.commit()

    return f"Request {new_request.id} created with {len(deps)} approvals required"

@app.route("/approve/<role>/<int:request_id>")
def approve(role, request_id):

    approval = Approval.query.filter_by(request_id=request_id, role=role).first()

    if not approval:
        return "Invalid approval"

    approval.approved = True
    db.session.commit()

    # check if all approvals completed
    approvals = Approval.query.filter_by(request_id=request_id).all()

    if all(a.approved for a in approvals):
        req = Request.query.get(request_id)
        req.status = "APPROVED"
        db.session.commit()
        return f"{role} approved. All approvals complete — Resource Unlocked!"

    return f"{role} approved. Waiting for others."

@app.route("/status/<int:request_id>")
def status(request_id):

    req = Request.query.get(request_id)
    approvals = Approval.query.filter_by(request_id=request_id).all()

    approved = [a.role for a in approvals if a.approved]
    pending = [a.role for a in approvals if not a.approved]

    response = f"<h2>Request {request_id} - {req.status}</h2>"

    response += "<h3>Approved:</h3>"
    for a in approved:
        response += f"✔ {a}<br>"

    response += "<h3>Waiting:</h3>"
    for p in pending:
        response += f"✖ {p}<br>"

    return response

@app.route("/equipment")
def equipment():
    items = Equipment.query.all()
    return render_template("equipment.html", items=items)

from datetime import datetime, timedelta

@app.route("/book/<int:equipment_id>", methods=["GET", "POST"])
def book(equipment_id):

    from flask import request

    user = request.args.get("user")

    if not user:
        return '''
        <form>
        Enter your name:
        <input name="user">
        <button type="submit">Continue</button>
        </form>
        '''

    equipment = Equipment.query.get(equipment_id)

    if equipment.status == "Down":
        return "Equipment not working"

    now = datetime.now()

    # If currently occupied → join queue
    if equipment.occupied_until and now < equipment.occupied_until:
        position = Queue.query.filter_by(equipment_id=equipment_id).count() + 1
        entry = Queue(equipment_id=equipment_id, user=user, position=position, active=False)
        db.session.add(entry)
        db.session.commit()
        return f"Added to queue at position {position}"

    # Otherwise allocate immediately
    end_time = now + timedelta(minutes=30)
    equipment.occupied_until = end_time
    db.session.commit()

    return f"{user} reserved {equipment.code} until {end_time}"


from datetime import datetime

def process_queue():

    equipments = Equipment.query.all()

    for eq in equipments:

        # if current user's time finished
        if eq.occupied_until and datetime.now() >= eq.occupied_until:

            next_user = Queue.query.filter_by(equipment_id=eq.id, active=False)\
                                   .order_by(Queue.position).first()

            if next_user:
                next_user.active = True
                eq.occupied_until = datetime.now()
                db.session.commit()

                # create dependency approvals automatically
                new_request = Request(resource_id=1, status="PENDING")
                db.session.add(new_request)
                db.session.commit()

                deps = Dependency.query.filter_by(resource_id=1).all()
                for d in deps:
                    db.session.add(Approval(request_id=new_request.id, role=d.role))

                db.session.commit()


@app.route("/process")
def process():
    process_queue()
    return "Queue processed"

@app.route("/search")
def search():

    from flask import request

    query = request.args.get("q")
    df = load_equipment()

    # filter by name
    if query:
        df = df[df["Equipment Name"].str.contains(query, case=False, na=False)]

    html = """
    <link rel="stylesheet" href="/static/style.css">
    <div class="header">NIT Jalandhar Equipment Portal</div>
    <div class="container">
    <h2>Search Equipment</h2>

    <form>
        <input name='q' placeholder='Enter equipment'>
        <button>Search</button>
    </form>

    <table border=1>
    <tr>
        <th>Lab</th>
        <th>Equipment</th>
        <th>ID</th>
        <th>Total</th>
        <th>In Use</th>
        <th>Available</th>
        <th>Action</th>
    </tr>
    """

    # build table rows
    for _, row in df.iterrows():
        eq_id = row["Equipment ID"]

        # live availability calculation
        active_users = Queue.query.filter_by(equipment_id=eq_id, active=True).count()
        total = int(row["Total Quantity"])
        available_slots = max(total - active_users, 0)

        html += f"""
        <tr>
            <td>{row['lab name']}</td>
            <td>{row['Equipment Name']}</td>
            <td>{eq_id}</td>
            <td>{total}</td>
            <td>{active_users}</td>
            <td>{available_slots}</td>
            <td><a href="/queue_sheet/{eq_id}"><button>View / Join</button></a></td>
        </tr>
        """

    html += """
    </table>
    </div>
    """

    return html


@app.route("/queue_sheet/<eq_code>")
def queue_sheet(eq_code):

    entries = Queue.query.filter_by(equipment_id=eq_code).order_by(Queue.position).all()

    # HEADER
    html = f"""
    <link rel="stylesheet" href="/static/style.css">
    <div class="header">NIT Jalandhar Equipment Portal</div>
    <div class="container">
    <h2>Queue for {eq_code}</h2>
    <hr>
    """

    # JOIN FORM (real Python, not inside string)
    html += f"""
    <h3>Join Queue</h3>
    <form action="/join/{eq_code}">
        <input name="user" placeholder="Enter your name" required>
        <input name="roll" placeholder="Roll Number" required>
        <button>Join</button>
    </form>
    <br>
    """

    # SHOW USERS
    for e in entries:
        if e.active:
            html += f"<div class='using'>{e.user} — USING <a href='/return/{eq_code}/{e.user}'>Return</a></div>"
        else:
            html += f"<div class='waiting'>{e.user} — Waiting</div>"

    # FOOTER
    html += "<br><a href='/search'><button>Back to Search</button></a>"
    html += "</div>"

    return html



@app.route("/join/<eq_code>")
def join(eq_code):

    from flask import request
    user = request.args.get("user")
    roll = request.args.get("roll")

    if not user or not roll:
        return "Invalid input"

    df = load_equipment()
    row = df[df["Equipment ID"] == eq_code].iloc[0]

    total = int(row["Total Quantity"])
    active_users = Queue.query.filter_by(equipment_id=eq_code, active=True).count()

    active = active_users < total
    position = Queue.query.filter_by(equipment_id=eq_code).count() + 1

    entry = Queue(equipment_id=eq_code, user=user, roll=roll, position=position, active=active)
    db.session.add(entry)
    db.session.commit()

    # NICE UI RESPONSE PAGE
    if active:
        message = f"""
        <h2>You can collect your equipment now</h2>
        <p><b>{user} ({roll})</b> has been allocated the equipment.</p>
        """
    else:
        waiting_no = position - active_users
        message = f"""
        <h2>You are waitlisted</h2>
        <p>Your queue position: <b>{waiting_no}</b></p>
        <a href="/queue_sheet/{eq_code}"><button>View Queue</button></a>
        """

    return f"""
    <link rel="stylesheet" href="/static/style.css">
    <div class="header">NIT Jalandhar Equipment Portal</div>
    <div class="container">{message}<br>
    <a href="/search"><button>Back to Search</button></a>
    </div>
    """

@app.route("/return/<eq_code>/<username>")
def return_item(eq_code, username):

    # find the active user
    entry = Queue.query.filter_by(equipment_id=eq_code, user=username, active=True).first()

    if not entry:
        return "No active booking found"

    # remove user completely
    db.session.delete(entry)
    db.session.commit()

    # reorder remaining queue positions
    remaining = Queue.query.filter_by(equipment_id=eq_code).order_by(Queue.position).all()

    for i, e in enumerate(remaining, start=1):
        e.position = i

    # activate next waiting user if slot available
    df = load_equipment()
    row = df[df["Equipment ID"] == eq_code].iloc[0]
    total = int(row["Total Quantity"])

    active_users = Queue.query.filter_by(equipment_id=eq_code, active=True).count()

    waiting = Queue.query.filter_by(equipment_id=eq_code, active=False).order_by(Queue.position).all()

    for w in waiting:
        if active_users < total:
            w.active = True
            active_users += 1

    db.session.commit()

    return f"""
    <link rel="stylesheet" href="/static/style.css">
    <div class="header">NIT Jalandhar Equipment Portal</div>
    <div class="container">
    <h2>Thanks for returning the equipment</h2>
    <a href="/search"><button>Back to Search</button></a>
    </div>
    """



@app.route("/columns")
def columns():
    df = load_equipment()
    return "<br>".join(df.columns)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
