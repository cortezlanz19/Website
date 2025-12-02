from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'besto-friends-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///besto_friends.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Pet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)  # 'cat' or 'dog'
    age = db.Column(db.String(50))
    breed = db.Column(db.String(100))
    description = db.Column(db.Text)
    image = db.Column(db.String(200))
    available = db.Column(db.Boolean, default=True)

class AdoptionApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    pet_id = db.Column(db.Integer, db.ForeignKey('pet.id'))
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    has_pets = db.Column(db.String(10))
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    amount = db.Column(db.Float, nullable=False)
    donation_type = db.Column(db.String(20))  # once, monthly
    name = db.Column(db.String(100))
    email = db.Column(db.String(120))
    status = db.Column(db.String(20), default='completed')
    donated_at = db.Column(db.DateTime, default=datetime.utcnow)

class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

# Routes
@app.route('/')
def index():
    # Get some featured pets for the homepage
    pets = Pet.query.filter_by(available=True).limit(4).all()
    return render_template('index.html', pets=pets)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['email'] = user.email
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered', 'error')
            return redirect(url_for('signup'))
        
        # Validate email and password
        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return redirect(url_for('signup'))
        
        # Create new user
        hashed_password = generate_password_hash(password)
        new_user = User(email=email, password=hashed_password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Account created successfully! Please login.', 'success')
            return redirect(url_for('login'))
        except:
            db.session.rollback()
            flash('An error occurred. Please try again.', 'error')
    
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/adopt', methods=['GET'])
def adopt():
    # Get filter parameters
    pet_type = request.args.get('type', '')
    age = request.args.get('age', '')
    breed_filter = request.args.get('breed', '')
    
    # Start with available pets
    query = Pet.query.filter_by(available=True)
    
    # Apply filters
    if pet_type:
        query = query.filter_by(type=pet_type)
    if age:
        # Simple age filtering (in real app, you'd parse the age string)
        if age == 'puppy':
            query = query.filter(Pet.age.ilike('%puppy%') | Pet.age.ilike('%kitten%') | Pet.age.contains('month'))
        elif age == 'young':
            query = query.filter(Pet.age.ilike('%1%') | Pet.age.ilike('%2%') | Pet.age.ilike('%3%'))
        elif age == 'adult':
            query = query.filter(Pet.age.ilike('%4%') | Pet.age.ilike('%5%') | Pet.age.ilike('%6%') | Pet.age.ilike('%7%'))
        elif age == 'senior':
            query = query.filter(Pet.age.ilike('%8%') | Pet.age.ilike('%9%') | Pet.age.ilike('%10%') | Pet.age.ilike('%senior%'))
    
    if breed_filter:
        query = query.filter(Pet.breed.ilike(f'%{breed_filter}%'))
    
    pets = query.all()
    return render_template('adopt.html', pets=pets)

@app.route('/submit_adoption', methods=['POST'])
def submit_adoption():
    if 'user_id' not in session:
        flash('Please login to submit an adoption application', 'error')
        return redirect(url_for('login'))
    
    try:
        application = AdoptionApplication(
            user_id=session['user_id'],
            pet_id=request.form.get('pet_id'),
            full_name=request.form['full_name'],
            phone=request.form['phone'],
            address=request.form['address'],
            has_pets=request.form.get('has_pets')
        )
        
        db.session.add(application)
        db.session.commit()
        
        flash('Adoption application submitted successfully! We will contact you soon.', 'success')
        return redirect(url_for('adopt'))
    except:
        db.session.rollback()
        flash('Error submitting application. Please try again.', 'error')
        return redirect(url_for('adopt'))

@app.route('/donate', methods=['GET', 'POST'])
def donate():
    if request.method == 'POST':
        if 'user_id' in session:
            user_id = session['user_id']
            email = session['email']
        else:
            user_id = None
            email = request.form.get('email')
        
        try:
            donation = Donation(
                user_id=user_id,
                amount=float(request.form['amount']),
                donation_type=request.form['donation_type'],
                name=request.form['name'],
                email=email,
                status='completed'
            )
            
            db.session.add(donation)
            db.session.commit()
            
            flash(f'Thank you for your ${donation.amount} donation!', 'success')
            return redirect(url_for('donate'))
        except:
            db.session.rollback()
            flash('Error processing donation. Please try again.', 'error')
    
    return render_template('donate.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form.get('subject', 'General Inquiry')
        message = request.form['message']
        
        try:
            contact_message = ContactMessage(
                name=name,
                email=email,
                subject=subject,
                message=message
            )
            
            db.session.add(contact_message)
            db.session.commit()
            
            flash('Thank you for your message! We will contact you soon.', 'success')
            return redirect(url_for('contact'))
        except:
            db.session.rollback()
            flash('Error sending message. Please try again.', 'error')
    
    return render_template('contact.html')

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Please login to view your profile', 'error')
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    
    # Get user's adoption applications
    applications = AdoptionApplication.query.filter_by(user_id=user_id).all()
    
    # Get user's donations
    donations = Donation.query.filter_by(user_id=user_id).all()
    
    return render_template('profile.html', 
                         applications=applications, 
                         donations=donations)

# API endpoint for processing donations (simulated)
@app.route('/api/process_payment', methods=['POST'])
def process_payment():
    data = request.json
    # In a real app, integrate with Stripe, PayPal, etc.
    return {'success': True, 'message': 'Payment processed successfully'}

# Create database tables and add sample data
with app.app_context():
    db.create_all()
    
    # Add sample pets if none exist
    if Pet.query.count() == 0:
        sample_pets = [
            Pet(name='Buddy', type='dog', age='2 years', breed='Golden Retriever', 
                description='Friendly and loves to play fetch. Great with kids and other dogs.', 
                image='dog1.jpg', available=True),
            Pet(name='Luna', type='cat', age='1 year', breed='Siamese', 
                description='Gentle and loves cuddles. Prefers a quiet home.', 
                image='cat1.jpg', available=True),
            Pet(name='Max', type='dog', age='3 years', breed='Beagle', 
                description='Energetic and great with kids. Loves long walks.', 
                image='dog2.jpg', available=True),
            Pet(name='Bella', type='cat', age='4 months', breed='Tabby', 
                description='Playful kitten looking for a loving home. Very curious and affectionate.', 
                image='cat2.jpg', available=True),
            Pet(name='Rocky', type='dog', age='5 years', breed='Labrador', 
                description='Loyal and gentle. Good with children and other pets.', 
                image='dog3.jpg', available=True),
            Pet(name='Milo', type='cat', age='2 years', breed='Maine Coon', 
                description='Fluffy and friendly. Loves attention and playing with toys.', 
                image='cat3.jpg', available=True),
            Pet(name='Charlie', type='dog', age='6 months', breed='Poodle', 
                description='Smart and playful puppy. Needs training and lots of love.', 
                image='dog4.jpg', available=True),
            Pet(name='Lucy', type='cat', age='3 years', breed='Persian', 
                description='Calm and elegant. Prefers a relaxed environment.', 
                image='cat4.jpg', available=True),
        ]
        db.session.bulk_save_objects(sample_pets)
        db.session.commit()
        print(f"Added {len(sample_pets)} sample pets to the database.")
    
    # Check if admin user exists
    admin_email = 'admin@bestofriends.org'
    if not User.query.filter_by(email=admin_email).first():
        hashed_password = generate_password_hash('admin123')
        admin_user = User(email=admin_email, password=hashed_password)
        db.session.add(admin_user)
        db.session.commit()
        print("Created admin user.")

# Error handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)