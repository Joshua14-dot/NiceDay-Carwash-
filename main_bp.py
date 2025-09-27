from flask import Blueprint, render_template, session, redirect, url_for

main_bp = Blueprint('main_pages', __name__)

@main_bp.route("/")
def landing_page():
    return render_template("index.html")

@main_bp.route("/about")
def about_page():
    return render_template("about.html")

@main_bp.route("/services")
def services_page():
    return render_template("services.html")

@main_bp.route("/home")
def home_page():
    if "account_logged_in" in session:
        if session['account_logged_in']['account_role'] == 'admin':
            return redirect(url_for('admin_panel.admin_dashboard'))
        else:
            return redirect(url_for('main_pages.services_page'))
    else:
        return redirect(url_for('main_pages.landing_page'))