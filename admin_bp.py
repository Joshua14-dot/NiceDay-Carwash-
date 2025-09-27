from flask import Blueprint, render_template, request, url_for, redirect, session, flash
import pymysql
from config import get_db_connection

admin_bp = Blueprint('admin_panel', __name__, url_prefix='/admin')

def admin_required():
    if "account_logged_in" not in session:
        flash("Please log in to access admin dashboard.")
        return redirect(url_for('authentication.admin_login'))
    
    if session['account_logged_in']['account_role'] != 'admin':
        flash("Access denied. Admin privileges required.")
        return redirect(url_for('main_pages.landing_page'))
    
    return None

@admin_bp.route("/dashboard")
def admin_dashboard():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = """
        SELECT b.*, s.service_name, s.price, a.account_username as client_name
        FROM bookings b
        JOIN services s ON b.service_id = s.service_id
        JOIN accounts a ON b.client_id = a.account_id
        ORDER BY b.created_at DESC
        """
        cursor.execute(sql)
        bookings = cursor.fetchall()
        
        sql = "SELECT * FROM services ORDER BY service_name"
        cursor.execute(sql)
        services = cursor.fetchall()
        
        sql = "SELECT account_id, account_username, account_role, account_email, created_at FROM accounts ORDER BY created_at DESC"
        cursor.execute(sql)
        accounts = cursor.fetchall()
        
        return render_template("admin_dashboard.html", 
                             bookings=bookings,
                             services=services, 
                             accounts=accounts,
                             logged_in_user=session['account_logged_in'])
    except Exception as e:
        flash(f"Error loading dashboard: {str(e)}")
        return redirect(url_for('main_pages.landing_page'))
    finally:
        if 'connection' in locals():
            connection.close()

@admin_bp.route("/add_service", methods=["POST"])
def add_service():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    service_name = request.form.get('service_name', '').strip()
    service_description = request.form.get('service_description', '').strip()
    price = request.form.get('price', '').strip()
    duration_minutes = request.form.get('duration_minutes', '').strip()

    if not all([service_name, price, duration_minutes]):
        flash("Service name, price, and duration are required.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    try:
        price = float(price)
        duration_minutes = int(duration_minutes)
        if price <= 0 or duration_minutes <= 0:
            flash("Price and duration must be positive numbers.")
            return redirect(url_for('admin_panel.admin_dashboard'))
    except ValueError:
        flash("Invalid price or duration format.")
        return redirect(url_for('admin_panel.admin_dashboard'))

    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "INSERT INTO services (service_name, service_description, price, duration_minutes) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (service_name, service_description, price, duration_minutes))
        connection.commit()
        flash("Service added successfully!")
    except Exception as e:
        flash(f"Error adding service: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('admin_panel.admin_dashboard'))

@admin_bp.route("/create_account", methods=["POST"])
def create_account():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    username = request.form.get('username_inp', '').strip()
    password = request.form.get('password_inp', '').strip()
    role = request.form.get('role_inp', '').strip()
    email = request.form.get('email_inp', '').strip()
    
    if not all([username, password, role, email]):
        flash("All fields are required.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    if role not in ['admin', 'client']:
        flash("Invalid role. Must be 'admin' or 'client'.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    if len(username) < 3:
        flash("Username must be at least 3 characters long.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    if len(password) < 6:
        flash("Password must be at least 6 characters long.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    if '@' not in email:
        flash("Please enter a valid email address.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "INSERT INTO accounts (account_username, account_password, account_role, account_email) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (username, password, role, email))
        connection.commit()
        flash(f"Account '{username}' created successfully!")
    except pymysql.IntegrityError:
        flash(f"Username '{username}' already exists!")
    except Exception as e:
        flash(f"Error creating account: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('admin_panel.admin_dashboard'))

@admin_bp.route("/delete_service", methods=["POST"])
def delete_service():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    service_id = request.form.get('service_id', '').strip()
    
    if not service_id:
        flash("Service ID is required.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    try:
        service_id = int(service_id)
    except ValueError:
        flash("Invalid service ID.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "SELECT COUNT(*) as booking_count FROM bookings WHERE service_id = %s AND status IN ('pending', 'confirmed', 'in_progress')"
        cursor.execute(sql, (service_id,))
        result = cursor.fetchone()
        
        if result['booking_count'] > 0:
            flash("Cannot delete service with active bookings. Please complete or cancel all bookings first.")
            return redirect(url_for('admin_panel.admin_dashboard'))
        
        sql = "DELETE FROM services WHERE service_id = %s"
        cursor.execute(sql, (service_id,))
        connection.commit()
        
        if cursor.rowcount > 0:
            flash("Service deleted successfully!")
        else:
            flash("Service not found.")
            
    except Exception as e:
        flash(f"Error deleting service: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('admin_panel.admin_dashboard'))

@admin_bp.route("/delete_booking", methods=["POST"])
def delete_booking():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    booking_id = request.form.get('booking_id', '').strip()
    
    if not booking_id:
        flash("Booking ID is required.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    try:
        booking_id = int(booking_id)
    except ValueError:
        flash("Invalid booking ID.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "DELETE FROM bookings WHERE booking_id = %s"
        cursor.execute(sql, (booking_id,))
        connection.commit()
        
        if cursor.rowcount > 0:
            flash("Booking deleted successfully!")
        else:
            flash("Booking not found.")
            
    except Exception as e:
        flash(f"Error deleting booking: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('admin_panel.admin_dashboard'))

@admin_bp.route("/delete_account", methods=["POST"])
def delete_account():
    auth_check = admin_required()
    if auth_check:
        return auth_check
    
    account_id = request.form.get('account_id', '').strip()
    
    if not account_id:
        flash("Account ID is required.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    try:
        account_id = int(account_id)
    except ValueError:
        flash("Invalid account ID.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    if account_id == session['account_logged_in']['account_id']:
        flash("You cannot delete your own account.")
        return redirect(url_for('admin_panel.admin_dashboard'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "SELECT COUNT(*) as booking_count FROM bookings WHERE client_id = %s AND status IN ('pending', 'confirmed', 'in_progress')"
        cursor.execute(sql, (account_id,))
        result = cursor.fetchone()
        
        if result['booking_count'] > 0:
            flash("Cannot delete account with active bookings. Please complete or cancel all bookings first.")
            return redirect(url_for('admin_panel.admin_dashboard'))
        
        sql = "SELECT account_username FROM accounts WHERE account_id = %s"
        cursor.execute(sql, (account_id,))
        account = cursor.fetchone()
        
        if not account:
            flash("Account not found.")
            return redirect(url_for('admin_panel.admin_dashboard'))
        
        sql = "DELETE FROM accounts WHERE account_id = %s"
        cursor.execute(sql, (account_id,))
        connection.commit()
        
        if cursor.rowcount > 0:
            flash(f"Account '{account['account_username']}' deleted successfully!")
        else:
            flash("Account not found.")
            
    except Exception as e:
        flash(f"Error deleting account: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('admin_panel.admin_dashboard'))
