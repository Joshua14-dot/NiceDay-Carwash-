from flask import Blueprint, render_template, request, url_for, redirect, session, flash, jsonify
from datetime import datetime
from config import get_db_connection

client_bp = Blueprint('client_services', __name__)

def client_required():
    if "account_logged_in" not in session:
        flash("Please log in to access this page.")
        return redirect(url_for('authentication.login_page'))
    return None

@client_bp.route("/my-bookings")
def my_bookings_page():
    auth_check = client_required()
    if auth_check:
        return auth_check
    
    if session['account_logged_in']['account_role'] != 'client':
        flash("Access denied. This page is for clients only.")
        return redirect(url_for('main_pages.landing_page'))
    
    return render_template("my_bookings.html")

@client_bp.route("/my_bookings")
def my_bookings():
    if "account_logged_in" not in session:
        return jsonify({"success": False, "message": "Please log in to view bookings"})
    
    if session['account_logged_in']['account_role'] != 'client':
        return jsonify({"success": False, "message": "Access denied"})
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = """
        SELECT b.*, s.service_name, s.price
        FROM bookings b
        JOIN services s ON b.service_id = s.service_id
        WHERE b.client_id = %s
        ORDER BY b.created_at DESC
        """
        cursor.execute(sql, (session['account_logged_in']['account_id'],))
        bookings = cursor.fetchall()
        
        for booking in bookings:
            if booking['booking_date']:
                booking['booking_date'] = booking['booking_date'].strftime('%Y-%m-%d')
            if booking['booking_time']:
                if hasattr(booking['booking_time'], 'strftime'):
                    booking['booking_time'] = booking['booking_time'].strftime('%H:%M')
                else:
                    booking['booking_time'] = str(booking['booking_time'])
            if booking['created_at']:
                booking['created_at'] = booking['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if booking['updated_at']:
                booking['updated_at'] = booking['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({"success": True, "bookings": bookings})
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Error loading bookings: {str(e)}"})
    finally:
        if connection:
            connection.close()

@client_bp.route("/book_service", methods=["POST"])
def book_service():
    auth_check = client_required()
    if auth_check:
        return auth_check
    
    service_id = request.form.get('service_id', '').strip()
    customer_name = request.form.get('customer_name', '').strip()
    customer_phone = request.form.get('customer_phone', '').strip()
    vehicle_type = request.form.get('vehicle_type', '').strip()
    booking_date = request.form.get('booking_date', '').strip()
    booking_time = request.form.get('booking_time', '').strip()
    notes = request.form.get('notes', '').strip()

    if not all([service_id, customer_name, vehicle_type, booking_date, booking_time]):
        flash("Service, customer name, vehicle type, date, and time are required.")
        return redirect(url_for('main_pages.services_page'))
    
    try:
        service_id = int(service_id)
    except ValueError:
        flash("Invalid service selection.")
        return redirect(url_for('main_pages.services_page'))
    
    try:
        datetime.strptime(booking_date, '%Y-%m-%d')
        datetime.strptime(booking_time, '%H:%M')
    except ValueError:
        flash("Invalid date or time format.")
        return redirect(url_for('main_pages.services_page'))

    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        sql = "SELECT service_id FROM services WHERE service_id = %s"
        cursor.execute(sql, (service_id,))
        if not cursor.fetchone():
            flash("Selected service does not exist.")
            return redirect(url_for('main_pages.services_page'))
        
        sql = "INSERT INTO bookings (client_id, service_id, customer_name, customer_phone, vehicle_type, booking_date, booking_time, notes) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        cursor.execute(sql, (session['account_logged_in']['account_id'], service_id, customer_name, customer_phone, vehicle_type, booking_date, booking_time, notes))
        connection.commit()
        flash("Booking created successfully!")
    except Exception as e:
        flash(f"Error creating booking: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    return redirect(url_for('main_pages.services_page'))

@client_bp.route("/booking_process", methods=["POST"])
def booking_process():
    auth_check = client_required()
    if auth_check:
        return auth_check
    
    action = request.form.get("action", '').strip()
    booking_id = request.form.get('booking_id', '').strip()
    
    if not action or not booking_id:
        flash("Invalid booking action or ID.")
        return redirect(url_for('main_pages.landing_page'))
    
    try:
        booking_id = int(booking_id)
    except ValueError:
        flash("Invalid booking ID.")
        return redirect(url_for('main_pages.landing_page'))
    
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        
        if session['account_logged_in']['account_role'] == 'admin':
            sql = "SELECT booking_id FROM bookings WHERE booking_id=%s"
            cursor.execute(sql, (booking_id,))
        else:
            sql = "SELECT booking_id FROM bookings WHERE booking_id=%s AND client_id=%s"
            cursor.execute(sql, (booking_id, session['account_logged_in']['account_id']))
        
        if not cursor.fetchone():
            flash("Booking not found or access denied.")
            return redirect(url_for('main_pages.landing_page'))

        if action == "cancel":
            sql = "UPDATE bookings SET status='cancelled' WHERE booking_id=%s"
            cursor.execute(sql, (booking_id,))
            flash("Booking cancelled successfully!")
        elif action == "update_status" and session['account_logged_in']['account_role'] == 'admin':
            new_status = request.form.get('status', '').strip()
            valid_statuses = ['pending', 'confirmed', 'in_progress', 'completed', 'cancelled']
            if new_status not in valid_statuses:
                flash("Invalid status.")
                return redirect(url_for('admin_panel.admin_dashboard'))
            sql = "UPDATE bookings SET status=%s WHERE booking_id=%s"
            cursor.execute(sql, (new_status, booking_id))
            flash("Booking status updated successfully!")
        else:
            flash("Invalid action.")
            return redirect(url_for('main_pages.landing_page'))
        
        connection.commit()
    except Exception as e:
        flash(f"Error processing booking: {str(e)}")
    finally:
        if connection:
            connection.close()
    
    if session['account_logged_in']['account_role'] == 'admin':
        return redirect(url_for('admin_panel.admin_dashboard'))
    else:
        return redirect(url_for('main_pages.services_page'))
