from flask import Flask, request, jsonify, redirect
from datetime import datetime, timedelta
import string
import random
import re
from urllib.parse import urlparse

app = Flask(__name__)

# In-memory storage (use a database in production)
url_storage = {}

def is_valid_url(url):
    """Validate URL format"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

def generate_shortcode(length=6):
    """Generate a random shortcode"""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def get_unique_shortcode():
    """Generate a unique shortcode that doesn't exist in storage"""
    while True:
        shortcode = generate_shortcode()
        if shortcode not in url_storage:
            return shortcode

@app.route('/shorturls', methods=['POST'])
def create_short_url():
    """Create a new shortened URL"""
    try:
        data = request.get_json()
        
        # Validate request data
        if not data or 'url' not in data:
            return jsonify({'error': 'URL is required'}), 400
        
        url = data['url']
        validity = data.get('validity', 30)  # Default to 30 minutes
        shortcode = data.get('shortcode', None)
        
        # Validate URL
        if not is_valid_url(url):
            return jsonify({'error': 'Invalid URL format'}), 400
        
        # Validate validity (must be positive integer)
        if not isinstance(validity, int) or validity <= 0:
            return jsonify({'error': 'Validity must be a positive integer'}), 400
        
        # Handle shortcode
        if shortcode:
            # Validate custom shortcode (alphanumeric only)
            if not re.match(r'^[a-zA-Z0-9]+$', shortcode):
                return jsonify({'error': 'Shortcode must be alphanumeric'}), 400
            
            # Check if shortcode already exists
            if shortcode in url_storage:
                return jsonify({'error': 'Shortcode already exists'}), 409
        else:
            # Generate unique shortcode
            shortcode = get_unique_shortcode()
        
        # Calculate expiry time
        expiry = datetime.now() + timedelta(minutes=validity)
        
        # Store the URL mapping
        url_storage[shortcode] = {
            'url': url,
            'expiry': expiry,
            'created': datetime.now()
        }
        
        # Build short link URL
        short_link = f"http://{request.host}/{shortcode}"
        
        # Return response
        response = {
            'shortLink': short_link,
            'expiry': expiry.strftime('%Y-%m-%dT%H:%M:%SZ')
        }
        
        return jsonify(response), 201
        
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/<shortcode>')
def redirect_short_url(shortcode):
    """Redirect to the original URL"""
    try:
        # Check if shortcode exists
        if shortcode not in url_storage:
            return jsonify({'error': 'Short URL not found'}), 404
        
        url_data = url_storage[shortcode]
        
        # Check if URL has expired
        if datetime.now() > url_data['expiry']:
            # Remove expired URL
            del url_storage[shortcode]
            return jsonify({'error': 'Short URL has expired'}), 410
        
        # Redirect to original URL
        return redirect(url_data['url'])
        
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/shorturls/<shortcode>', methods=['GET'])
def get_url_info(shortcode):
    """Get information about a shortened URL"""
    try:
        if shortcode not in url_storage:
            return jsonify({'error': 'Short URL not found'}), 404
        
        url_data = url_storage[shortcode]
        
        # Check if expired
        if datetime.now() > url_data['expiry']:
            del url_storage[shortcode]
            return jsonify({'error': 'Short URL has expired'}), 410
        
        response = {
            'shortcode': shortcode,
            'url': url_data['url'],
            'created': url_data['created'].strftime('%Y-%m-%dT%H:%M:%SZ'),
            'expiry': url_data['expiry'].strftime('%Y-%m-%dT%H:%M:%SZ')
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/shorturls/<shortcode>', methods=['DELETE'])
def delete_short_url(shortcode):
    """Delete a shortened URL"""
    try:
        if shortcode not in url_storage:
            return jsonify({'error': 'Short URL not found'}), 404
        
        del url_storage[shortcode]
        return jsonify({'message': 'Short URL deleted successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ'),
        'active_urls': len(url_storage)
    }), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
