from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Resource like projector, extension cord
class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    available = db.Column(db.Boolean, default=True)


# Which roles required for a resource
class Dependency(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(db.Integer, db.ForeignKey('resource.id'))
    role = db.Column(db.String(50))  # Guard / Clerk / Lab


# Borrow request made by user
class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(db.Integer)
    status = db.Column(db.String(50), default="PENDING")


# Individual approvals
class Approval(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer)
    role = db.Column(db.String(50))
    approved = db.Column(db.Boolean, default=False)

# physical equipment unit
class Equipment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))        # Oscilloscope
    lab = db.Column(db.String(100))         # ECE Lab 1
    station = db.Column(db.String(50))      # ECE-01
    code = db.Column(db.String(50))         # OSC-204
    status = db.Column(db.String(20))       # Working / Down
    from datetime import datetime
    occupied_until = db.Column(db.DateTime, nullable=True)


# queue for booking
class Queue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.String(100))
    user = db.Column(db.String(100))
    roll = db.Column(db.String(50))
    position = db.Column(db.Integer)
    active = db.Column(db.Boolean)


