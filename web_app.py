"""
Web Application: web_app.py
Flask-based web interface for AI Chatbot with authentication support.
Supports both Guest (limited) and Authenticated (full access) modes.
"""

from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import json
import os
from datetime import timedelta
from tools import ProductTools
from ai_agent import AIAgent
from config import SECRET_KEY
import jwt

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Session configuration
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['SESSION_PERMANENT'] = True

# CORS configuration
CORS(app, supports_credentials=True, origins='*')

print("Initializing AI-powered Chatbot...")

def get_client_ip(request) -> str:
    """
    Extract real client IP address from Flask request.
    Handles proxy scenarios (X-Forwarded-For).
    """
    # Priority 1: X-Forwarded-For (proxy/load balancer)
    x_forwarded_for = request.headers.get('X-Forwarded-For')
    if x_forwarded_for:
        client_ip = x_forwarded_for.split(',')[0].strip()
        return client_ip
    
    # Priority 2: X-Real-IP (single proxy)
    x_real_ip = request.headers.get('X-Real-IP')
    if x_real_ip:
        return x_real_ip
    
    # Priority 3: Direct connection
    return request.remote_addr or '0.0.0.0'


@app.route('/')
def index():
    """Render main chat interface"""
    # Get authentication parameters
    token = request.args.get('token')
    user_name = request.args.get('usr_name', 'Guest')
    
    # Initialize session if needed
    if 'history' not in session:
        session['history'] = []
    
    if token:
        # Validate token and set authentication
        session['is_authenticated'] = True
        session['user_name'] = user_name
        session['token'] = token
    else:
        session['is_authenticated'] = False
        session['user_name'] = 'Guest'
    
    session.modified = True
    
    return render_template('index.html', 
                         user_name=session.get('user_name'),
                         is_authenticated=session.get('is_authenticated', False))


@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Main chat endpoint - processes user messages and returns AI responses.
    
    Request JSON:
        {
            "message": str,
            "is_search": bool (optional)
        }
    
    Response JSON:
        {
            "message": str,
            "type": str,
            "is_html": bool,
            "assets": list (optional),
            "diamond_id": str (optional)
        }
    """
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        is_search_param = data.get('is_search', False)
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Get authentication status
        is_authenticated = session.get('is_authenticated', False)
        user_token = session.get('token')
        
        # Initialize tools and agent with user context
        client_ip = get_client_ip(request)
        product_tools = ProductTools(user_token=user_token, client_ip=client_ip)
        ai_agent = AIAgent(product_tools)
        
        # Initialize history if needed
        if 'history' not in session:
            session['history'] = []
        
        # Get conversation context
        last_product_id = session.get('last_product_id')
        history = session.get('history', [])
        
        # Process query through AI agent
        response = ai_agent.process_query(
            user_message=user_message,
            history=history,
            is_authenticated=is_authenticated,
            last_product_id=last_product_id,
            is_search=is_search_param
        )
        
        # Update session history
        session['history'].append({
            'role': 'user',
            'content': user_message,
            'type': 'text'
        })
        
        session['history'].append({
            'role': 'assistant',
            'content': response.get('message', ''),
            'type': response.get('type', 'text'),
            'is_html': response.get('is_html', False),
            'assets': response.get('assets', [])
        })
        
        # Limit history size
        if len(session['history']) > 30:
            session['history'] = session['history'][-30:]
        
        # Update last product ID if present
        if 'diamond_id' in response:
            session['last_product_id'] = response['diamond_id']
        
        session.modified = True
        
        return jsonify(response)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/clear', methods=['POST'])
def clear_history():
    """Clear conversation history while preserving login state"""
    # Preserve auth data
    is_authenticated = session.get('is_authenticated', False)
    user_name = session.get('user_name')
    token = session.get('token')
    
    # Clear session
    session.clear()

    # Restore auth data
    if is_authenticated:
        session['is_authenticated'] = True
        session['user_name'] = user_name
        session['token'] = token
    
    session.modified = True
    return jsonify({'message': 'History cleared'})


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'AI Chatbot'})


if __name__ == '__main__':
    print("="*60)
    print(f"Starting AI Chatbot Web Application...")
    print(f"Environment: {'Production' if not app.debug else 'Development'}")
    print("="*60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)