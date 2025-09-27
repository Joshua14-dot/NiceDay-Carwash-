from flask import Blueprint, render_template, request, url_for, redirect, session, flash
import pymysql
from config import get_db_connection

auth_bp = Blueprint('authentication', __name__)

@auth_bp.route("/login")
def login_page():
    return render_template("login.html")

@auth_bp.route("/register")
def register_page():
    return render_template("register.html")

@auth_bp.route("/admin/login")
def admin_login():
    session.pop('_flashes', None)
    return render_template("admin_login.html")

@auth_bp.route("/login_process", methods=["POST"])
def login_process():
    user = request.form.get('user_inp', '').strip()
    password = request.form.get('pass_inp', '').strip()
    
    if not user or not password:
        flash("Username and password are required.")
        return redirect(url_for('main_pages.landing_page'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "SELECT * FROM accounts WHERE account_username=%s AND account_password=%s"
        cursor.execute(sql, (user, password))
        account_found = cursor.fetchone()
        
        if account_found:
            session['account_logged_in'] = account_found
            
            if account_found['account_role'] == 'admin':
                return redirect(url_for('admin_panel.admin_dashboard'))
            else:
                return redirect(url_for('main_pages.landing_page'))
        else:
            flash("Invalid username or password. Please try again.")
            return redirect(url_for('main_pages.landing_page'))
    except Exception as e:
        flash(f"Login error: {str(e)}")
        return redirect(url_for('main_pages.landing_page'))
    finally:
        if connection:
            connection.close()

@auth_bp.route("/logout")
def logout():
    session.pop('account_logged_in', None)
    return redirect(url_for('main_pages.landing_page'))

@auth_bp.route("/register_process", methods=["POST"])
def register_process():
    full_name = request.form.get('full_name', '').strip()
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    phone = request.form.get('phone', '').strip()
    password = request.form.get('password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()
    
    if not all([full_name, username, email, password, confirm_password]):
        flash("All fields except phone are required.")
        return redirect(url_for('authentication.register_page'))
    
    if password != confirm_password:
        flash("Passwords do not match. Please try again.")
        return redirect(url_for('authentication.register_page'))
    
    if len(username) < 3:
        flash("Username must be at least 3 characters long.")
        return redirect(url_for('authentication.register_page'))
    
    if len(password) < 6:
        flash("Password must be at least 6 characters long.")
        return redirect(url_for('authentication.register_page'))
    
    if '@' not in email:
        flash("Please enter a valid email address.")
        return redirect(url_for('authentication.register_page'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "SELECT account_username FROM accounts WHERE account_username = %s"
        cursor.execute(sql, (username,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            flash(f"Username '{username}' already exists! Please choose a different username.")
            return redirect(url_for('authentication.register_page'))
        
        sql = "SELECT account_email FROM accounts WHERE account_email = %s"
        cursor.execute(sql, (email,))
        existing_email = cursor.fetchone()
        
        if existing_email:
            flash(f"Email '{email}' is already registered! Please use a different email.")
            return redirect(url_for('authentication.register_page'))
        
        sql = "INSERT INTO accounts (account_username, account_password, account_role, account_email, full_name, phone) VALUES (%s, %s, %s, %s, %s, %s)"
        cursor.execute(sql, (username, password, 'client', email, full_name, phone))
        connection.commit()
        
        flash(f"Account created successfully! You can now login with username '{username}'.")
        return redirect(url_for('authentication.login_page'))
        
    except pymysql.IntegrityError as e:
        flash(f"Registration failed: {str(e)}")
        return redirect(url_for('authentication.register_page'))
    except Exception as e:
        flash(f"An error occurred: {str(e)}")
        return redirect(url_for('authentication.register_page'))
    finally:
        if connection:
            connection.close()
