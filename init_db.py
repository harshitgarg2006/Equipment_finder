from app import app
from models import db, Equipment

with app.app_context():
    db.drop_all()
    db.create_all()

    items = [
        Equipment(name="Oscilloscope", lab="ECE Lab 1", station="ECE-01", code="OSC-204", status="Working"),
        Equipment(name="Oscilloscope", lab="ECE Lab 1", station="ECE-02", code="OSC-205", status="Working"),
        Equipment(name="PC", lab="ECE Lab 1", station="ECE-03", code="PC-112", status="Down"),
    ]

    db.session.add_all(items)
    db.session.commit()

print("Equipment loaded")
