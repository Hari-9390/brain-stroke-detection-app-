from flask import Flask, render_template, request, redirect, url_for, session, flash
import pickle
import numpy as np
from datetime import datetime
import json
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Secure random secret key

# Configuration
app.config['USERS_FILE'] = 'users.json'
app.config['HISTORY_FILE'] = 'history.json'
app.config['MODEL_FILE'] = 'model.pkl'

# Load ML model
try:
    model = pickle.load(open(app.config['MODEL_FILE'], 'rb'))
except FileNotFoundError:
    raise Exception(f"Model file {app.config['MODEL_FILE']} not found")

# Load or initialize user data
def load_data(filename):
    if os.path.exists(filename):
        with open(filename, 'r') as file:
            return json.load(file)
    return {}

def save_data(data, filename):
    with open(filename, 'w') as file:
        json.dump(data, file)

users = load_data(app.config['USERS_FILE'])
prediction_history = load_data(app.config['HISTORY_FILE'])

@app.route('/')
def home():
    if 'user' in session:
        return render_template('index.html', user=session['user'])
    return redirect(url_for('landing'))

# New landing page route
@app.route('/landing')
def landing():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash('Please fill in all fields', 'error')
            return render_template('login.html')
            
        if email in users and check_password_hash(users[email], password):
            session['user'] = email
            return redirect(url_for('home'))
            
        flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user' in session:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash('Please fill in all fields', 'error')
            return render_template('register.html')
            
        if email in users:
            flash('Email already registered', 'error')
            return render_template('register.html')
            
        users[email] = generate_password_hash(password)
        save_data(users, app.config['USERS_FILE'])
        flash('Registration successful! Please login', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    try:
        # Get form data
        form_data = {
            'gender': int(request.form.get('gender', 0)),
            'age': float(request.form.get('age', 0)),
            'hypertension': int(request.form.get('hypertension', 0)),
            'heart_disease': int(request.form.get('heart_disease', 0)),
            'ever_married': int(request.form.get('ever_married', 0)),
            'work_type': int(request.form.get('work_type', 0)),
            'residence_type': int(request.form.get('residence_type', 0)),
            'avg_glucose_level': float(request.form.get('avg_glucose_level', 0)),
            'bmi': float(request.form.get('bmi', 0)),
            'smoking_status': int(request.form.get('smoking_status', 0))
        }

        # Validate inputs
        if form_data['age'] <= 0 or form_data['age'] > 120:
            flash('Please enter a valid age', 'error')
            return redirect(url_for('home'))
            
        # Make prediction
        features = np.array([list(form_data.values())])
        prediction = model.predict(features)
        result = "⚠ High Risk of Stroke" if prediction[0] == 1 else "✅ Low Risk of Stroke"

        # Save to history
        user = session['user']
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if user not in prediction_history:
            prediction_history[user] = []
            
        prediction_history[user].append({
            'result': result,
            'time': timestamp,
            'details': form_data
        })
        
        save_data(prediction_history, app.config['HISTORY_FILE'])
        
        return render_template('result.html', result=result, user=user)
        
    except Exception as e:
        flash('An error occurred during prediction', 'error')
        return redirect(url_for('home'))

@app.route('/history')
def history():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    user_history = prediction_history.get(session['user'], [])
    return render_template('history.html', history=user_history, user=session['user'])

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('landing'))

if __name__ == '__main__':
    app.run(debug=True)