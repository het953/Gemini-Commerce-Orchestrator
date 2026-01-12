"""
Tools Module: tools.py
Handles external API interactions for product search and data retrieval
"""

import requests
import json
import math
import urllib3
from typing import Dict, List, Optional, Any
from config import (
    API_URL, 
    API_TOKEN,
    CERT_PROVIDER_A_URL,
    CERT_PROVIDER_B_URL,
    CERT_PROVIDER_C_URL,
    CERT_BASE_URL
)

# Disable SSL warnings for development (remove in production)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Contact API URL
CONTACT_US_API_URL = "https://api.company-x.com/v1/contact/locations"

# ============================================================================
# MEDIA TYPE DEFINITIONS
# ============================================================================
# Defines which API fields map to which media types
# Prevents showing media that doesn't exist in the API response

MEDIA_TYPE_MAPPINGS = {
    'video': {
        # Field Name: (API_Field, Display_Label, Aliases)
        '360': ('video_360_url', '360° Video', ['360', '360 video', 'v360']),
        'product': ('product_video_url', 'Product Video', ['product', 'main video']),
        'demo': ('demo_video_url', 'Demo Video', ['demo', 'demonstration']),
    },
    'image': {
        # Field Name: (API_Field, Display_Label, Aliases)
        'product': ('image_url', 'Product Image', ['image', 'photo', 'picture']),
        'detail': ('detail_image_url', 'Detail Image', ['detail', 'close-up']),
        'diagram': ('diagram_url', 'Technical Diagram', ['diagram', 'schematic']),
    },
    'certificate': {
        # Certificate is special - constructed from cert_id + cert_type fields
        'cert': (None, 'Certificate', ['cert', 'certificate', 'verification']),
    }
}

# Invalid values that should be treated as "not available"
INVALID_MEDIA_VALUES = ['', 'nan', 'None', '-', '0', 'NULL', None, 'null', 'undefined']

class ProductTools:
    """
    Collection of tools that the AI can use to query the external API.
    """
    
    def __init__(self, user_token=None, client_ip=None):
        """
        Initialize tools with user authentication token
        
        Args:
            user_token: User's authentication token (defaults to system token)
            client_ip: Client's IP address for logging/security
        """
        self.user_token = user_token or API_TOKEN
        self.client_ip = client_ip
        
        if not self.user_token:
            raise ValueError("API_TOKEN is not set.")
        
        self.api_url = API_URL
        self.base_payload = {
            "action": "search",
            "response_format": "json",
            "source": "chatbot"
        }
        
        print(f"[ProductTools] Initialized with API URL: {self.api_url}")
        print(f"[ProductTools] Token present: {bool(self.user_token)}")

    def _get_headers(self):
        """Generate headers with current user token"""
        return {
            'Authorization': f"Bearer {self.user_token}",
            'Content-Type': 'application/json'
        }
    
    def _is_valid_media_url(self, url: Any) -> bool:
        """
        Strict validation: Only returns True if URL is valid and not in INVALID list.
        """
        if url in INVALID_MEDIA_VALUES:
            return False
        
        url_str = str(url).strip()
        
        # Must start with http:// or https://
        if not (url_str.startswith('http://') or url_str.startswith('https://')):
            return False
        
        # Must have reasonable length
        if len(url_str) < 10:
            return False
        
        return True
    
    def _extract_media_value(self, product: Dict[str, Any], field_name: str) -> Optional[str]:
        """
        Safely extract and validate a media URL from product data.
        Returns None if field doesn't exist or contains invalid value.
        """
        value = product.get(field_name)
        
        if self._is_valid_media_url(value):
            return str(value).strip()
        
        return None

    def _normalize_value(self, key: str, value: str) -> str:
        """
        Helper to convert full words to API codes
        Example: 'Excellent' → 'EX', 'Very Good' → 'VG'
        """
        val_upper = str(value).upper().strip()

        # Category normalization
        if key == 'category':
            category_mapping = {
                'PREMIUM': 'PREMIUM',
                'STANDARD': 'STANDARD',
                'ECONOMY': 'ECONOMY',
                'LUXURY': 'LUXURY'
            }
            return category_mapping.get(val_upper, val_upper)
        
        # Grading Mapping (Quality, Grade)
        if key in ['quality_grade', 'grade']:
            mapping = {
                'EXCELLENT': 'EX',
                'VERY GOOD': 'VG',
                'GOOD': 'GD',
                'FAIR': 'FR',
                'POOR': 'PR'
            }
            return mapping.get(val_upper, val_upper)
        
        return val_upper
    
    def _map_filters(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map AI-friendly terms to API keys and normalize values
        
        Example:
            {'price': '1000-2000', 'category': 'Premium'} 
            → {'price_range': '1000-2000', 'category': 'PREMIUM'}
        """
        mapped = {}
        key_map = {
            'price': 'price_range',
            'cost': 'price_range',
            'size': 'size',
            'weight': 'weight',
            'category': 'category',
            'type': 'product_type',
            'quality': 'quality_grade',
            'grade': 'quality_grade',
            'cert': 'cert_type',
            'certification': 'cert_type',
        }

        for k, v in kwargs.items():
            clean_key = k.lower()
            if clean_key in key_map:
                api_key = key_map[clean_key]
                # Apply normalization for certain fields
                if api_key in ['category', 'product_type', 'quality_grade']:
                    mapped[api_key] = self._normalize_value(api_key, v)
                else:
                    mapped[api_key] = v
            else:
                mapped[k] = v
        
        print(f"[ProductTools] Mapped filters: {mapped}")
        return mapped

    def search_products(self, **kwargs) -> Dict[str, Any]:
        """
        Search for products using the external API
        
        Args:
            **kwargs: Filter parameters (price_range, category, size, etc.)
            
        Returns:
            Dict with 'success', 'data', 'count', 'message' keys
        """
        try:
            # Map user-friendly params to API params
            filters = self._map_filters(kwargs)
            
            # Build request payload
            payload = {**self.base_payload, **filters}
            
            # Add pagination
            limit = kwargs.get('limit', 10)
            offset = kwargs.get('offset', 0)
            payload['limit'] = limit
            payload['offset'] = offset
            
            # Add sorting if specified
            if 'orderby' in kwargs:
                payload['sort'] = kwargs['orderby']
            
            print(f"[API Request] URL: {self.api_url}")
            print(f"[API Request] Payload: {json.dumps(payload, indent=2)}")
            
            # Make API request
            response = requests.post(
                self.api_url,
                headers=self._get_headers(),
                json=payload,
                verify=False,  # Remove in production with proper SSL
                timeout=30
            )
            
            print(f"[API Response] Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                # Extract results from API response
                # Adjust based on your actual API response structure
                results = data.get('results', data.get('data', []))
                total_count = data.get('total', len(results))
                
                return {
                    'success': True,
                    'data': results,
                    'count': total_count,
                    'limit': limit,
                    'offset': offset,
                    'filters_applied': filters
                }
            
            elif response.status_code == 401:
                return {
                    'success': False,
                    'error': 'Authentication failed. Please check API token.',
                    'data': []
                }
            
            elif response.status_code == 403:
                return {
                    'success': False,
                    'error': 'Access forbidden. IP restriction or insufficient permissions.',
                    'ip_restricted': True,
                    'data': []
                }
            
            else:
                return {
                    'success': False,
                    'error': f'API error: {response.status_code}',
                    'data': []
                }
                
        except requests.exceptions.Timeout:
            print("[API Error] Request timeout")
            return {
                'success': False,
                'error': 'Request timeout. Please try again.',
                'data': []
            }
        
        except Exception as e:
            print(f"[API Error] {str(e)}")
            return {
                'success': False,
                'error': f'Search failed: {str(e)}',
                'data': []
            }

    def get_product_summary(self, product_id: str) -> Dict[str, Any]:
        """
        Get comprehensive summary of a specific product
        
        Args:
            product_id: The product's unique identifier
            
        Returns:
            Dict with product details or error message
        """
        try:
            # Search for specific product
            result = self.search_products(product_id=product_id, limit=1)
            
            if result['success'] and result['data']:
                product = result['data'][0]
                
                # Format summary with key attributes
                summary = {
                    'product_id': product.get('product_id'),
                    'name': product.get('name'),
                    'category': product.get('category'),
                    'price': product.get('price'),
                    'quality_grade': product.get('quality_grade'),
                    'certification': product.get('cert_type'),
                    'availability': product.get('in_stock', True),
                    'description': product.get('description', '')
                }
                
                return {
                    'success': True,
                    'summary': summary,
                    'raw_data': product
                }
            
            return {
                'success': False,
                'error': f'Product {product_id} not found'
            }
            
        except Exception as e:
            print(f"[Error] get_product_summary: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_specific_parameters(self, product_id: str, parameters: List[str]) -> Dict[str, Any]:
        """
        Get specific parameters/attributes for a product
        
        Args:
            product_id: The product identifier
            parameters: List of parameter names to retrieve
            
        Returns:
            Dict with requested parameters
        """
        try:
            result = self.get_product_summary(product_id)
            
            if not result['success']:
                return result
            
            product = result['raw_data']
            
            # Extract only requested parameters
            extracted = {}
            for param in parameters:
                # Handle case-insensitive parameter names
                value = product.get(param) or product.get(param.lower())
                extracted[param] = value if value not in INVALID_MEDIA_VALUES else 'Not available'
            
            return {
                'success': True,
                'product_id': product_id,
                'parameters': extracted
            }
            
        except Exception as e:
            print(f"[Error] get_specific_parameters: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_product_assets(self, product_id: str, asset_types: List[str]) -> List[Dict[str, Any]]:
        """
        Get media assets (videos, images, certificates) for a product
        
        Args:
            product_id: Product identifier
            asset_types: List of asset types ('video', 'image', 'certificate')
            
        Returns:
            List of asset dictionaries with 'type', 'label', 'url' keys
        """
        try:
            # Get product data
            result = self.get_product_summary(product_id)
            
            if not result['success']:
                print(f"[Media] Product {product_id} not found")
                return []
            
            product = result['raw_data']
            assets = []
            
            # Helper function to check if keywords match
            def matches_keywords(media_key: str, aliases: List[str]) -> bool:
                # Check if any alias matches the requested asset types
                for asset_type_req in asset_types:
                    if media_key in asset_type_req.lower() or any(
                        alias.lower() in asset_type_req.lower() for alias in aliases
                    ):
                        return True
                return False
            
            # Extract videos
            if 'video' in asset_types:
                video_mappings = MEDIA_TYPE_MAPPINGS['video']
                
                for media_key, (api_field, display_label, aliases) in video_mappings.items():
                    if not matches_keywords(media_key, aliases):
                        continue
                    
                    url = self._extract_media_value(product, api_field)
                    
                    if url:
                        assets.append({
                            'type': 'video',
                            'label': display_label,
                            'url': url,
                            'media_key': media_key
                        })
                        print(f"[Media] ✓ Found {display_label}")
            
            # Extract images
            if 'image' in asset_types:
                image_mappings = MEDIA_TYPE_MAPPINGS['image']
                
                for media_key, (api_field, display_label, aliases) in image_mappings.items():
                    if not matches_keywords(media_key, aliases):
                        continue
                    
                    url = self._extract_media_value(product, api_field)
                    
                    if url:
                        assets.append({
                            'type': 'image',
                            'label': display_label,
                            'url': url,
                            'media_key': media_key
                        })
                        print(f"[Media] ✓ Found {display_label}")
            
            # Extract certificate
            if 'certificate' in asset_types:
                # Check if product has a certificate URL directly
                cert_url = product.get('certificate_url', '').strip()
                cert_id = product.get('cert_id', '').strip()
                cert_type = product.get('cert_type', '').strip()
                
                if cert_url and cert_url not in INVALID_MEDIA_VALUES:
                    # Use direct URL from API
                    assets.append({
                        'type': 'certificate',
                        'label': f'{cert_type} Certificate' if cert_type else 'Certificate',
                        'url': cert_url,
                        'cert_no': cert_id
                    })
                elif cert_id and cert_id not in INVALID_MEDIA_VALUES:
                    # Construct URL based on certification type
                    cert_url = self._construct_certificate_url(cert_type, cert_id)
                    
                    if cert_url:
                        assets.append({
                            'type': 'certificate',
                            'label': f'{cert_type} Certificate',
                            'url': cert_url,
                            'cert_no': cert_id,
                            'cert_type': cert_type
                        })
            
            return assets
            
        except Exception as e:
            print(f"[Error] get_product_assets: {e}")
            return []
    
    def _construct_certificate_url(self, cert_type: str, cert_number: str) -> str:
        """
        Construct certificate URL based on certification provider
        
        Args:
            cert_type: Type of certification (Provider A, B, C, etc.)
            cert_number: Certificate number
            
        Returns:
            Full URL to certificate verification page
        """
        cert_upper = cert_type.upper() if cert_type else ''
        
        if cert_upper == 'PROVIDER_A':
            return CERT_PROVIDER_A_URL.format(cert_number=cert_number)
        elif cert_upper == 'PROVIDER_B':
            return CERT_PROVIDER_B_URL.format(cert_number=cert_number)
        elif cert_upper == 'PROVIDER_C':
            return CERT_PROVIDER_C_URL.format(cert_number=cert_number)
        else:
            # Default to provider A if unknown
            return CERT_PROVIDER_A_URL.format(cert_number=cert_number)

    def get_contact_locations(self) -> Dict[str, Any]:
        """
        Get company office locations and contact information
        
        Returns:
            Dict with location data
        """
        try:
            response = requests.get(
                CONTACT_US_API_URL,
                headers=self._get_headers(),
                verify=False,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'locations': data.get('locations', [])
                }
            
            return {
                'success': False,
                'error': 'Unable to fetch locations'
            }
            
        except Exception as e:
            print(f"[Error] get_contact_locations: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def save_chat_history(self, role: str, message: str):
        """
        Save chat interaction to external system
        
        Args:
            role: 'Client' or 'Bot'
            message: Message content
        """
        try:
            # This would save to your backend's chat history endpoint
            # Placeholder implementation
            print(f"[Chat History] {role}: {message[:50]}...")
            
        except Exception as e:
            print(f"[Error] save_chat_history: {e}")


# ============================================================================
# TOOL DEFINITIONS FOR GEMINI FUNCTION CALLING
# ============================================================================

TOOL_DEFINITIONS = [
    {
        "name": "get_contact_locations",
        "description": "Get company office locations, addresses, phone numbers, and contact information for all branches worldwide.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_product_summary",
        "description": "Get a comprehensive summary of all key attributes for a specific product.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "The product's unique identifier"
                }
            },
            "required": ["product_id"]
        }
    },
    {
        "name": "get_specific_parameters",
        "description": "Get specific parameters/attributes for a product.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "The product's unique identifier"
                },
                "parameters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of parameter names to retrieve"
                }
            },
            "required": ["product_id", "parameters"]
        }
    },
    {
        "name": "search_products",
        "description": "Search for products based on various criteria.",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Product category"},
                "price_range": {"type": "string", "description": "Price range (e.g., '1000-2000')"},
                "quality_grade": {"type": "string", "description": "Quality grade (EX, VG, GD)"},
                "orderby": {
                    "type": "string", 
                    "description": "Sorting format: 'field|direction'. Use '|d' for Descending, '|a' for Ascending. (e.g. 'price|d')"
                },
                "limit": {"type": "integer", "default": 10, "description": "Number of results"},
                "offset": {"type": "integer", "default": 0, "description": "Offset for pagination"}
            }
        }
    },
    {
        "name": "get_product_assets",
        "description": "Get media assets (videos, images, certificates) for a product.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string", "description": "Product identifier"},
                "asset_types": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["video", "image", "certificate"]},
                    "description": "Types of assets to retrieve"
                }
            },
            "required": ["product_id", "asset_types"]
        }
    }
]