from fastapi import FastAPI
from pymongo import MongoClient
app = FastAPI()

client = MongoClient("mongodb://localhost:27017/")
db = client["CogniDB"]
collection = db["file_records"]

@app.get('/')
def hello():
    return{'message':"Hello world"}

@app.get('/check-db')
def check_db():
    return {"status": "Connected", "database": db.name}

