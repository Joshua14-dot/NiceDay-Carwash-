import pymysql
from flask import flash

def get_db_connection():
    try:
        return pymysql.connect(
            host="localhost",
            user="root",
            password="Joswa200627",
            database="carwash_db",
            cursorclass=pymysql.cursors.DictCursor
        )
    except pymysql.Error as e:
        print(f"Database connection error: {e}")
        flash("Database connection failed. Please try again later.")
        raise

class Config:
    SECRET_KEY = "qwerty123"
    UPLOAD_FOLDER = "static/uploads/"
