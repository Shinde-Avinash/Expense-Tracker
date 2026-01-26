from flask import Blueprint, render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from app import db
from app.models import Transaction, Category
from app.forms import TransactionForm, CategoryForm
from datetime import datetime, timedelta
from sqlalchemy import func, extract
import csv
from io import StringIO

main = Blueprint('main', __name__)

@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main.route('/dashboard')
@login_required
def dashboard():
    # Get current month's data
    now = datetime.utcnow()
    current_month = now.month
    current_year = now.year
    
    # Calculate totals
    total_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'income',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or 0
    
    total_expense = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or 0
    
    balance = total_income - total_expense
    
    # New Statistics
    savings_rate = 0
    if total_income > 0:
        savings_rate = (balance / total_income) * 100
        
    days_in_month = (datetime(current_year, current_month % 12 + 1, 1) - timedelta(days=1)).day if current_month < 12 else 31
    avg_daily_spend = total_expense / max(now.day, 1) # Average up to today
    
    max_transaction = db.session.query(func.max(Transaction.amount)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or 0
    
    # Get top spending category
    top_category = db.session.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(Category.name).order_by(func.sum(Transaction.amount).desc()).first()
    
    # Get recent transactions
    recent_transactions = Transaction.query.filter_by(user_id=current_user.id).order_by(
        Transaction.transaction_date.desc(), Transaction.created_at.desc()
    ).limit(5).all()
    
    # Get category-wise expense data for charts
    category_expenses = db.session.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(Category.name).all()
    
    return render_template('dashboard.html',
                         total_income=total_income,
                         total_expense=total_expense,
                         balance=balance,
                         savings_rate=savings_rate,
                         avg_daily_spend=avg_daily_spend,
                         max_transaction=max_transaction,
                         top_category=top_category,
                         recent_transactions=recent_transactions,
                         category_expenses=category_expenses)

@main.route('/transactions')
@login_required
def transactions():
    # Get filters from query parameters
    filter_type = request.args.get('type', 'all')
    filter_category = request.args.get('category', 'all')
    filter_date = request.args.get('date', '')
    
    # Base query
    query = Transaction.query.filter_by(user_id=current_user.id)
    
    # Apply filters
    if filter_type != 'all':
        query = query.filter_by(type=filter_type)
    
    if filter_category != 'all':
        query = query.filter_by(category_id=int(filter_category))
    
    if filter_date:
        try:
            date_obj = datetime.strptime(filter_date, '%Y-%m-%d').date()
            query = query.filter_by(transaction_date=date_obj)
        except ValueError:
            pass
    
    # Get all transactions
    all_transactions = query.order_by(
        Transaction.transaction_date.desc(), Transaction.created_at.desc()
    ).all()
    
    # Get all categories for filter dropdown
    categories = Category.query.filter(
        (Category.user_id == current_user.id) | (Category.user_id == None)
    ).all()
    
    return render_template('transactions.html',
                         transactions=all_transactions,
                         categories=categories,
                         filter_type=filter_type,
                         filter_category=filter_category,
                         filter_date=filter_date)

@main.route('/transactions/add', methods=['GET', 'POST'])
@login_required
def add_transaction():
    form = TransactionForm()
    
    # Populate category choices
    categories = Category.query.filter(
        (Category.user_id == current_user.id) | (Category.user_id == None)
    ).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        transaction = Transaction(
            user_id=current_user.id,
            amount=form.amount.data,
            type=form.type.data,
            description=form.description.data,
            category_id=form.category_id.data,
            transaction_date=form.transaction_date.data
        )
        db.session.add(transaction)
        db.session.commit()
        flash('Transaction added successfully!', 'success')
        return redirect(url_for('main.transactions'))
    
    return render_template('add_transaction.html', form=form)

@main.route('/transactions/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_transaction(id):
    transaction = Transaction.query.get_or_404(id)
    
    # Ensure user owns this transaction
    if transaction.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.transactions'))
    
    form = TransactionForm(obj=transaction)
    
    # Populate category choices
    categories = Category.query.filter(
        (Category.user_id == current_user.id) | (Category.user_id == None)
    ).all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        transaction.amount = form.amount.data
        transaction.type = form.type.data
        transaction.description = form.description.data
        transaction.category_id = form.category_id.data
        transaction.transaction_date = form.transaction_date.data
        db.session.commit()
        flash('Transaction updated successfully!', 'success')
        return redirect(url_for('main.transactions'))
    
    return render_template('edit_transaction.html', form=form, transaction=transaction)

@main.route('/transactions/delete/<int:id>')
@login_required
def delete_transaction(id):
    transaction = Transaction.query.get_or_404(id)
    
    # Ensure user owns this transaction
    if transaction.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.transactions'))
    
    db.session.delete(transaction)
    db.session.commit()
    flash('Transaction deleted successfully!', 'success')
    return redirect(url_for('main.transactions'))

@main.route('/categories')
@login_required
def categories():
    # Get default categories
    default_categories = Category.query.filter_by(user_id=None).all()
    
    # Get user's custom categories
    user_categories = Category.query.filter_by(user_id=current_user.id).all()
    
    return render_template('categories.html',
                         default_categories=default_categories,
                         user_categories=user_categories)

@main.route('/categories/add', methods=['GET', 'POST'])
@login_required
def add_category():
    form = CategoryForm()
    
    if form.validate_on_submit():
        category = Category(name=form.name.data, user_id=current_user.id)
        db.session.add(category)
        db.session.commit()
        flash('Category added successfully!', 'success')
        return redirect(url_for('main.categories'))
    
    return render_template('add_category.html', form=form)

@main.route('/categories/delete/<int:id>')
@login_required
def delete_category(id):
    category = Category.query.get_or_404(id)
    
    # Ensure user owns this category
    if category.user_id != current_user.id:
        flash('Cannot delete default categories.', 'danger')
        return redirect(url_for('main.categories'))
    
    # Check if category has transactions
    if category.transactions:
        flash('Cannot delete category with existing transactions.', 'danger')
        return redirect(url_for('main.categories'))
    
    db.session.delete(category)
    db.session.commit()
    flash('Category deleted successfully!', 'success')
    return redirect(url_for('main.categories'))

@main.route('/reports')
@login_required
def reports():
    # Get month and year from query parameters
    month = request.args.get('month', datetime.utcnow().month, type=int)
    year = request.args.get('year', datetime.utcnow().year, type=int)
    
    # Calculate totals for selected month
    total_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'income',
        extract('month', Transaction.transaction_date) == month,
        extract('year', Transaction.transaction_date) == year
    ).scalar() or 0
    
    total_expense = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == month,
        extract('year', Transaction.transaction_date) == year
    ).scalar() or 0
    
    savings = total_income - total_expense
    
    # Get category breakdown
    category_breakdown = db.session.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'expense',
        extract('month', Transaction.transaction_date) == month,
        extract('year', Transaction.transaction_date) == year
    ).group_by(Category.name).all()
    
    return render_template('reports.html',
                         month=month,
                         year=year,
                         total_income=total_income,
                         total_expense=total_expense,
                         savings=savings,
                         category_breakdown=category_breakdown)

@main.route('/reports/export-csv')
@login_required
def export_csv():
    # Get month and year from query parameters
    month = request.args.get('month', datetime.utcnow().month, type=int)
    year = request.args.get('year', datetime.utcnow().year, type=int)
    
    # Get transactions for selected month
    transactions = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        extract('month', Transaction.transaction_date) == month,
        extract('year', Transaction.transaction_date) == year
    ).order_by(Transaction.transaction_date.desc()).all()
    
    # Create CSV
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(['Date', 'Type', 'Category', 'Description', 'Amount'])
    
    for t in transactions:
        writer.writerow([
            t.transaction_date.strftime('%Y-%m-%d'),
            t.type.capitalize(),
            t.category.name,
            t.description or '',
            f'{t.amount:.2f}'
        ])
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename=transactions_{month}_{year}.csv"
    output.headers["Content-type"] = "text/csv"
    return output
