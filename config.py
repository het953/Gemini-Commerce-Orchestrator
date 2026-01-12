"""
Configuration File: config.py
Contains API keys, model settings, and application configuration
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Use absolute path for .env to ensure it's found in all environments
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, '.env')
load_dotenv(ENV_PATH)

print(f"[Config] Loading .env from: {ENV_PATH}")
print(f"[Config] API Token found: {bool(os.getenv('API_TOKEN'))}")

# ============================================================================
# GOOGLE GEMINI API CONFIGURATION
# ============================================================================

# Get API key from environment variable
# Get your key at: https://makersuite.google.com/app/apikey
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')

# Gemini Model Configuration
MODEL_NAME = os.getenv('MODEL_NAME', 'models/gemini-2.0-flash')

# Model Parameters
TEMPERATURE = float(os.getenv('TEMPERATURE', '0.7'))
MAX_OUTPUT_TOKENS = int(os.getenv('MAX_OUTPUT_TOKENS', '2048'))
TOP_P = float(os.getenv('TOP_P', '0.95'))
TOP_K = int(os.getenv('TOP_K', '40'))

# ============================================================================
# EXTERNAL API CONFIGURATION
# ============================================================================

# Main API endpoint for product search
API_URL = os.getenv('API_URL', 'https://api.company-x.com/v1/products/search')
API_TOKEN = os.getenv('API_TOKEN')  # MUST be set in .env

# Contact/Location API endpoint
CONTACT_API_URL = os.getenv('CONTACT_API_URL', 'https://api.company-x.com/v1/contact/locations')

# ============================================================================
# APPLICATION SETTINGS
# ============================================================================

# Conversation History
MAX_HISTORY = int(os.getenv('MAX_HISTORY', '20'))
CONTEXT_MESSAGES = int(os.getenv('CONTEXT_MESSAGES', '5'))

# Display Settings
DEFAULT_DISPLAY_ROWS = int(os.getenv('DEFAULT_DISPLAY_ROWS', '10'))
MAX_SEARCH_RESULTS = int(os.getenv('MAX_SEARCH_RESULTS', '50'))

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

TRAINING_LOG_FILE = os.getenv('TRAINING_LOG_FILE', 'training_log.jsonl')
ENABLE_LOGGING = os.getenv('ENABLE_LOGGING', 'True').lower() == 'true'
LOG_ROTATION_SIZE = int(os.getenv('LOG_ROTATION_SIZE', '10000'))

# ============================================================================
# ASSET URL CONFIGURATION
# ============================================================================

# Base URLs for media assets
MEDIA_BASE_URL = os.getenv('MEDIA_BASE_URL', 'https://cdn.company-x.com')
VIDEO_BASE_URL = f"{MEDIA_BASE_URL}/videos"
IMAGE_BASE_URL = f"{MEDIA_BASE_URL}/images"
CERT_BASE_URL = f"{MEDIA_BASE_URL}/certificates"

# External certification/verification URLs (example for product authentication)
CERT_PROVIDER_A_URL = "https://verify.provider-a.com/cert?id={cert_number}"
CERT_PROVIDER_B_URL = "https://verify.provider-b.com/report/{cert_number}"
CERT_PROVIDER_C_URL = "https://check.provider-c.com/?cert={cert_number}"

# ============================================================================
# FEATURE FLAGS
# ============================================================================

ENABLE_VIDEO_ASSETS = os.getenv('ENABLE_VIDEO_ASSETS', 'True').lower() == 'true'
ENABLE_IMAGE_ASSETS = os.getenv('ENABLE_IMAGE_ASSETS', 'True').lower() == 'true'
ENABLE_CERTIFICATES = os.getenv('ENABLE_CERTIFICATES', 'True').lower() == 'true'
ENABLE_SEARCH = os.getenv('ENABLE_SEARCH', 'True').lower() == 'true'
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

# ============================================================================
# FLASK CONFIGURATION
# ============================================================================

SECRET_KEY = os.getenv('SECRET_KEY', os.urandom(24).hex())
SESSION_TYPE = os.getenv('SESSION_TYPE', 'filesystem')
PERMANENT_SESSION_LIFETIME_HOURS = int(os.getenv('PERMANENT_SESSION_LIFETIME_HOURS', '24'))
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*')

# ============================================================================
# PARAMETER MAPPING CONFIGURATION
# ============================================================================

# Maps user-friendly terms to API field names
# Customize this based on your API's expected parameters
COMMON_PARAMETERS = {
    'price': 'price_range',
    'cost': 'price_range',
    'rate': 'price_range',
    'size': 'size',
    'weight': 'weight',
    'category': 'category',
    'type': 'product_type',
    'quality': 'quality_grade',
    'grade': 'quality_grade',
    'certification': 'cert_type',
    'cert': 'cert_type',
    'cert_number': 'cert_id',
    'location': 'location',
    'stock': 'stock_id',
    'id': 'product_id',
}

# ============================================================================
# AI PROMPT CONFIGURATION
# ============================================================================

AI_PERSONALITY = os.getenv('AI_PERSONALITY', 'friendly_expert')
RESPONSE_STYLE = {
    'professional': 'formal and detailed',
    'friendly_expert': 'warm, helpful, and knowledgeable',
    'casual': 'conversational and relaxed'
}

# ============================================================================
# PERFORMANCE SETTINGS
# ============================================================================

ENABLE_CACHE = os.getenv('ENABLE_CACHE', 'False').lower() == 'true'
CACHE_TIMEOUT = int(os.getenv('CACHE_TIMEOUT', '300'))
RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'False').lower() == 'true'
RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))

# ============================================================================
# OAUTH/SSO CONFIGURATION
# ============================================================================

OAUTH_CLIENT_ID = os.getenv('OAUTH_CLIENT_ID')
OAUTH_AUTHORIZATION_URL = os.getenv('OAUTH_AUTHORIZATION_URL')
OAUTH_REDIRECT_URI = os.getenv('OAUTH_REDIRECT_URI')
OAUTH_CALLBACK_URL = os.getenv('OAUTH_CALLBACK_URL')

# ============================================================================
# VALIDATION
# ============================================================================

def validate_config():
    """Validate critical configuration settings"""
    issues = []
    
    # Check Gemini API Key
    if not GEMINI_API_KEY:
        issues.append("⚠️  GEMINI_API_KEY not set. Get your key at: https://makersuite.google.com/app/apikey")
    
    # Check External API Token
    if not API_TOKEN:
        issues.append("⚠️  API_TOKEN not set in .env file. External API calls will fail.")
        
    # Check API URL
    if not API_URL:
        issues.append(f"⚠️  API_URL not configured properly")

    # Check Model Name
    valid_models = [
        'models/gemini-2.0-flash-lite',
        'models/gemini-2.0-flash',
        'models/gemini-1.5-pro',
        'models/gemini-1.5-flash'
    ]
    if MODEL_NAME not in valid_models:
        issues.append(f"⚠️  MODEL_NAME '{MODEL_NAME}' may not be valid. Valid options: {', '.join(valid_models)}")
    
    return issues

# ============================================================================
# CONFIGURATION SUMMARY
# ============================================================================

def print_config_summary():
    """Print configuration summary for debugging"""
    print("\n" + "="*60)
    print("CONFIGURATION SUMMARY")
    print("="*60)
    print(f"Model: {MODEL_NAME}")
    print(f"Gemini API Key: {'✓ Set' if GEMINI_API_KEY else '✗ Not configured'}")
    print(f"External API URL: {API_URL}")
    print(f"External API Token: {'✓ Set' if API_TOKEN else '✗ NOT CONFIGURED'}")
    print(f"Data Source: Live External API")
    print(f"Logging: {'Enabled' if ENABLE_LOGGING else 'Disabled'}")
    print(f"Debug Mode: {'On' if DEBUG else 'Off'}")
    print(f"OAuth URL: {OAUTH_AUTHORIZATION_URL}")
    print("="*60 + "\n")
    
    # Show validation issues
    issues = validate_config()
    if issues:
        print("CONFIGURATION ISSUES:")
        for issue in issues:
            print(f"  {issue}")
        print()

# Auto-validate on import if in debug mode
if DEBUG:
    issues = validate_config()
    if issues and __name__ != '__main__':
        print("\n⚠️  Configuration Issues Detected:")
        for issue in issues:
            print(f"  {issue}")
        print()

# ============================================================================
# EXAMPLE .env FILE
# ============================================================================

ENV_EXAMPLE = """
# Copy this to .env file and update with your values

# Gemini API Configuration
GEMINI_API_KEY=your_gemini_api_key_here
MODEL_NAME=models/gemini-2.0-flash
TEMPERATURE=0.7

# External API Configuration
API_URL=https://api.company-x.com/v1/products/search
API_TOKEN=your_api_token_here

# Application Settings
MAX_HISTORY=20
DEFAULT_DISPLAY_ROWS=10

# Logging
ENABLE_LOGGING=True
TRAINING_LOG_FILE=training_log.jsonl

# Flask
DEBUG=True
SECRET_KEY=your_secret_key_here

# Features
ENABLE_VIDEO_ASSETS=True
ENABLE_IMAGE_ASSETS=True
ENABLE_CERTIFICATES=True

# OAuth Configuration (if using SSO)
OAUTH_CLIENT_ID=your_client_id
OAUTH_AUTHORIZATION_URL=https://auth.company-x.com/oauth/authorize
OAUTH_REDIRECT_URI=http://localhost:5000/auth/callback
"""

if __name__ == "__main__":
    print_config_summary()
    
    # Create example .env file if it doesn't exist
    if not os.path.exists('.env'):
        print("Creating example .env file...")
        with open('.env.example', 'w') as f:
            f.write(ENV_EXAMPLE.strip())
        print("✓ Created .env.example file")
        print("  Copy it to .env and update with your values")