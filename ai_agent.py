"""
AI Agent: ai_agent.py
Orchestrates interactions with Gemini API using tool calling and conversation management.
Supports two operational modes: Guest (limited) and Authenticated (full access).
"""

import json
import re
import google.generativeai as genai
from datetime import datetime
from typing import Dict, List, Any, Optional
from tools import ProductTools, TOOL_DEFINITIONS
from config import GEMINI_API_KEY, MODEL_NAME

# ============================================================================
# KNOWLEDGE BASE - Generic E-Commerce Example
# ============================================================================

COMPANY_KNOWLEDGE_BASE = """
*** COMPANY INFORMATION ***

[WHO WE ARE]
- **Company Name:** Company X - Premium E-Commerce Solutions
- **Tagline:** "Quality You Can Trust"
- **Our Journey:** Established in 2010, we've grown from a small startup to a leading 
  online marketplace specializing in premium products.
- **Our Mission:** To provide customers with authenticated, high-quality products backed 
  by transparent sourcing and exceptional customer service.

[OUR PRODUCTS]
- **What We Offer:** Curated selection of premium products across multiple categories
- **Our Range:** From entry-level to luxury items, all certified for authenticity
- **Quality Assurance:** Every product comes with certification and verification
- **Innovation:** We use advanced imaging and 3D visualization for product viewing

[CUSTOMER SERVICE]
- **Support:** 24/7 customer support via email, phone, and live chat
- **Returns:** 30-day hassle-free return policy
- **Shipping:** Fast, secure shipping with insurance
- **Authentication:** All products verified by third-party certifiers

*** FREQUENTLY ASKED QUESTIONS ***

## PURCHASING & SHOPPING

**Q: How do I search for products?**
A: You can search by category, price range, quality grade, or specific attributes. 
Our AI-powered search helps you find exactly what you're looking for.

**Q: Are your products authentic?**
A: Yes. Every product comes with a certificate of authenticity from recognized 
third-party verifiers. We never sell counterfeit or misrepresented items.

**Q: What payment methods do you accept?**
A: We accept all major credit cards, PayPal, and bank transfers for qualified buyers.

## PRODUCT INFORMATION

**Q: How can I view products in detail?**
A: Most products include:
- High-resolution images
- 360° videos for detailed inspection
- Technical diagrams and specifications
- Certification documents

**Q: What if I need help choosing?**
A: Our AI assistant can help you filter options based on your preferences and budget. 
You can also contact our expert team for personalized recommendations.

## ORDERING & DELIVERY

**Q: How do I place an order?**
A: Browse our catalog, add items to cart, and proceed to checkout. You'll need to 
create an account for purchase tracking and authentication.

**Q: Is international shipping available?**
A: Yes, we ship worldwide with secure carriers. Shipping costs and delivery times 
vary by location.

**Q: How can I track my order?**
A: Log into your account and visit "Order History" to see real-time tracking 
information for all your purchases.

## ACCOUNT & SECURITY

**Q: Do I need an account to browse?**
A: You can browse our catalog as a guest, but an account is required to make 
purchases and access full product details.

**Q: Is my data secure?**
A: Yes. We use industry-standard encryption and never share your personal 
information with third parties except as necessary to complete your order.

**Q: How do I reset my password?**
A: Click "Forgot Password" on the login page and follow the email instructions.

## RETURNS & SUPPORT

**Q: What is your return policy?**
A: We offer 30-day returns on most items. Products must be in original condition 
with all documentation. Contact support@company-x.com to initiate a return.

**Q: How do I contact customer support?**
A: Email: support@company-x.com
Phone: +1-800-COMPANY-X
Live Chat: Available on our website 24/7

"""

# Company website sitemap for reference links
COMPANY_SITEMAP = {
    "Home": "https://www.company-x.com/",
    "Products": "https://www.company-x.com/products",
    "About Us": "https://www.company-x.com/about",
    "Contact": "https://www.company-x.com/contact",
    "FAQ": "https://www.company-x.com/faq",
    "Returns": "https://www.company-x.com/returns",
    "Privacy Policy": "https://www.company-x.com/privacy",
    "Terms of Service": "https://www.company-x.com/terms"
}

class AIAgent:
    """
    AI orchestrator with intelligent tool routing and conversation management.
    Uses Gemini 2.0 Flash with Google Search grounding for dynamic responses.
    
    Key Features:
    - Intent classification (search vs. informational vs. transactional)
    - Dynamic tool calling based on user query
    - Stateful conversation management
    - Support for guest and authenticated modes
    """
    
    def __init__(self, product_tools: ProductTools):
        """
        Initialize AI Agent with tool connections
        
        Args:
            product_tools: Instance of ProductTools for API interactions
        """
        self.tools = product_tools
        
        # Initialize Gemini API
        genai.configure(api_key=GEMINI_API_KEY)
        
        # Model for logical operations (intent classification, off-topic detection)
        self.logic_model = genai.GenerativeModel(MODEL_NAME)
        
        # Model with Google Search integration for general queries
        self.search_tool = {
            'google_search_retrieval': {
                'dynamic_retrieval_config': {
                    'mode': 'dynamic',
                    'dynamic_threshold': 0.6
                }
            }
        }
        
        self.content_model = genai.GenerativeModel(
            MODEL_NAME,
            tools=[self.search_tool]
        )
    
    def _get_relevant_links(self, query: str) -> List[str]:
        """
        Returns relevant company website links based on the query topic.
        
        Args:
            query: User's query text
            
        Returns:
            List of relevant URL strings
        """
        query_lower = query.lower()
        relevant_links = []
        
        # Simple keyword matching for demo purposes
        link_mapping = {
            "About Us": ["about", "company", "who", "history"],
            "Contact": ["contact", "phone", "email", "support", "help"],
            "Products": ["products", "catalog", "browse", "shop"],
            "FAQ": ["faq", "question", "help", "how to"],
            "Returns": ["return", "refund", "exchange"],
            "Privacy Policy": ["privacy", "data", "security"],
            "Terms of Service": ["terms", "conditions", "legal"]
        }
        
        for page_name, keywords in link_mapping.items():
            if any(keyword in query_lower for keyword in keywords):
                link_str = f"{page_name}: {COMPANY_SITEMAP[page_name]}"
                if link_str not in relevant_links:
                    relevant_links.append(link_str)
        
        return relevant_links

    def _check_inventory_intent(self, message: str) -> bool:
        """
        Detect if user is trying to search for products in inventory.
        
        Args:
            message: User's message
            
        Returns:
            True if inventory search is intended
        """
        # Keywords that indicate product search
        search_keywords = [
            'search', 'find', 'show', 'looking for', 'need',
            'browse', 'view', 'see', 'display', 'list',
            'available', 'stock', 'products', 'items'
        ]
        
        msg_lower = message.lower()
        
        # Check for search keywords
        for keyword in search_keywords:
            if keyword in msg_lower:
                return True
        
        # Check for questions about products
        if any(word in msg_lower for word in ['what', 'which', 'how many']):
            if any(word in msg_lower for word in ['product', 'item', 'available', 'stock']):
                return True
        
        return False

    def _check_off_topic(self, message: str) -> tuple:
        """
        Check if query is off-topic (not related to company products/services).
        Uses fuzzy matching to handle typos.
        
        Args:
            message: User's message
            
        Returns:
            Tuple of (is_off_topic: bool, reason: Optional[str])
        """
        msg_clean = re.sub(r'[^\w\s]', '', message.lower().strip())
        
        if not msg_clean:
            return (False, None)
        
        # Define on-topic keywords
        on_topic_keywords = [
            # Core business terms
            "product", "item", "price", "cost", "buy", "purchase",
            "quality", "grade", "certification", "authentic",
            
            # Actions
            "search", "find", "show", "view", "browse",
            
            # Company
            "company", "about", "contact", "support",
            
            # Common greetings (always allowed)
            "hi", "hello", "hey", "help", "thanks"
        ]
        
        # Check for keyword match
        for keyword in on_topic_keywords:
            if keyword in msg_clean:
                return (False, None)
        
        # If no keywords match, use AI classification
        prompt = f"""Determine if this query is OFF-TOPIC for an e-commerce chatbot.

Query: "{message}"

ON-TOPIC queries include:
- Product search, browsing, purchasing
- Company information, policies, support
- General shopping questions
- Greetings and pleasantries

OFF-TOPIC queries include:
- General knowledge questions unrelated to shopping
- Personal advice, health, politics
- Entertainment, sports, news

Respond with JSON: {{"is_off_topic": true/false, "reason": "brief explanation"}}"""

        try:
            response = self.logic_model.generate_content(prompt)
            text = response.text.replace('```json', '').replace('```', '').strip()
            data = json.loads(text)
            is_off_topic = data.get('is_off_topic', False)
            reason = data.get('reason', 'No reason provided')
            return (is_off_topic, reason)
        except Exception as e:
            print(f"[Off-Topic Check] Error: {e}")
            # If classification fails, assume on-topic to avoid blocking valid queries
            return (False, None)

    def _generate_login_required_message(self) -> str:
        """
        Generate HTML message prompting user to log in for full access.
        
        Returns:
            HTML formatted string
        """
        return f'''
        <div style="padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    border-radius: 12px; color: white; margin: 10px 0;">
            <h3 style="margin: 0 0 10px 0;">🔐 Login Required</h3>
            <p style="margin: 0 0 15px 0;">
                To view detailed product information and make purchases, please log in to your account.
            </p>
            <p style="margin: 0;">
                <strong>Why log in?</strong><br>
                • Access full product catalog<br>
                • View detailed specifications<br>
                • Save favorites and track orders<br>
                • Secure checkout process
            </p>
        </div>
        '''

    def process_query(
        self,
        user_message: str,
        history: List[Dict],
        is_authenticated: bool = False,
        last_product_id: str = None,
        user_code: str = None,
        is_search: bool = False
    ) -> Dict[str, Any]:
        """
        Main entry point for processing user queries.
        
        Workflow:
        1. Check if query is off-topic
        2. Classify intent (search, info, transactional)
        3. Route to appropriate tool or generate response
        4. Return formatted result
        
        Args:
            user_message: The user's query
            history: Conversation history
            is_authenticated: Whether user is logged in
            last_product_id: ID of last product discussed
            user_code: User's unique identifier
            is_search: Force search behavior
            
        Returns:
            Dict containing response message, type, and any assets
        """
        
        # Step 1: Off-topic detection
        is_off_topic, reason = self._check_off_topic(user_message)
        
        if is_off_topic:
            return {
                'message': f"I apologize, but I can only assist with product-related queries "
                          f"and company information. {reason}",
                'type': 'text',
                'is_html': False
            }
        
        # Step 2: Check authentication requirements
        if not is_authenticated and self._check_inventory_intent(user_message):
            return {
                'message': self._generate_login_required_message(),
                'type': 'text',
                'is_html': True
            }
        
        # Step 3: Build context for AI
        context = self._build_context(
            user_message=user_message,
            history=history,
            last_product_id=last_product_id,
            knowledge_base=COMPANY_KNOWLEDGE_BASE
        )
        
        # Step 4: Attempt tool calling with Gemini
        try:
            tool_model = genai.GenerativeModel(
                MODEL_NAME,
                tools=[TOOL_DEFINITIONS]
            )
            
            response = tool_model.generate_content(context)
            
            # Check if AI wants to use a tool
            if response.candidates[0].content.parts:
                first_part = response.candidates[0].content.parts[0]
                
                if hasattr(first_part, 'function_call'):
                    # Tool was called - execute it
                    return self._execute_tool_call(first_part.function_call)
            
            # No tool called - generate conversational response
            return self._generate_conversational_response(user_message, history)
            
        except Exception as e:
            print(f"[AI Agent] Error in process_query: {e}")
            return {
                'message': "I apologize, but I encountered an error processing your request. "
                          "Please try again or contact support if the issue persists.",
                'type': 'text',
                'is_html': False
            }

    def _build_context(
        self,
        user_message: str,
        history: List[Dict],
        last_product_id: str = None,
        knowledge_base: str = None
    ) -> str:
        """
        Build conversation context for the AI model.
        
        Args:
            user_message: Current user query
            history: Previous conversation turns
            last_product_id: Product ID from previous context
            knowledge_base: Company knowledge to inject
            
        Returns:
            Formatted context string
        """
        context_parts = []
        
        # Add knowledge base
        if knowledge_base:
            context_parts.append(f"COMPANY INFORMATION:\n{knowledge_base}\n")
        
        # Add conversation history (last 5 turns)
        if history:
            recent_history = history[-5:]
            context_parts.append("CONVERSATION HISTORY:")
            for msg in recent_history:
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                # Strip HTML for cleaner context
                content_clean = re.sub(r'<[^>]+>', '', content)
                context_parts.append(f"{role.upper()}: {content_clean}")
        
        # Add current context
        if last_product_id:
            context_parts.append(f"CURRENT PRODUCT: {last_product_id}")
        
        # Add current query
        context_parts.append(f"\nCURRENT QUERY: {user_message}")
        
        return "\n".join(context_parts)

    def _execute_tool_call(self, function_call) -> Dict[str, Any]:
        """
        Execute the tool/function that Gemini selected.
        
        Args:
            function_call: Gemini's function call object
            
        Returns:
            Formatted response dict
        """
        tool_name = function_call.name
        tool_args = dict(function_call.args)
        
        print(f"[Tool Execution] {tool_name} with args: {tool_args}")
        
        # Route to appropriate tool method
        if tool_name == 'search_products':
            result = self.tools.search_products(**tool_args)
            return self._format_search_results(result)
        
        elif tool_name == 'get_product_summary':
            result = self.tools.get_product_summary(tool_args['product_id'])
            return self._format_product_summary(result)
        
        elif tool_name == 'get_product_assets':
            assets = self.tools.get_product_assets(
                tool_args['product_id'],
                tool_args['asset_types']
            )
            return self._format_assets_response(assets, tool_args['product_id'])
        
        elif tool_name == 'get_contact_locations':
            result = self.tools.get_contact_locations()
            return self._format_contact_info(result)
        
        else:
            return {
                'message': f"Tool '{tool_name}' is not yet implemented.",
                'type': 'text',
                'is_html': False
            }

    def _format_search_results(self, result: Dict) -> Dict[str, Any]:
        """
        Format search results into user-friendly HTML table.
        
        Args:
            result: Result dict from search_products tool
            
        Returns:
            Formatted response dict
        """
        if not result.get('success'):
            return {
                'message': f"Search failed: {result.get('error', 'Unknown error')}",
                'type': 'text',
                'is_html': False
            }
        
        products = result.get('data', [])
        
        if not products:
            return {
                'message': "No products found matching your criteria. Try adjusting your search filters.",
                'type': 'text',
                'is_html': False
            }
        
        # Build HTML table
        html = f'''
        <div style="margin: 15px 0;">
            <p>Found <strong>{result.get('count', len(products))}</strong> products:</p>
            <table style="width: 100%; border-collapse: collapse; margin-top: 10px;">
                <thead style="background: #f5f5f5;">
                    <tr>
                        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">ID</th>
                        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Name</th>
                        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Price</th>
                        <th style="padding: 10px; text-align: left; border: 1px solid #ddd;">Category</th>
                    </tr>
                </thead>
                <tbody>
        '''
        
        for product in products[:10]:  # Limit to 10 results
            html += f'''
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd;">{product.get('product_id', 'N/A')}</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{product.get('name', 'N/A')}</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">${product.get('price', 'N/A')}</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{product.get('category', 'N/A')}</td>
                </tr>
            '''
        
        html += '''
                </tbody>
            </table>
        </div>
        '''
        
        return {
            'message': html,
            'type': 'text',
            'is_html': True,
            'tool_name': 'search_products',
            'tool_result': result
        }

    def _format_product_summary(self, result: Dict) -> Dict[str, Any]:
        """Format product summary into readable response"""
        if not result.get('success'):
            return {
                'message': result.get('error', 'Product not found'),
                'type': 'text',
                'is_html': False
            }
        
        summary = result.get('summary', {})
        
        html = f'''
        <div style="padding: 15px; background: #f9f9f9; border-radius: 8px; margin: 10px 0;">
            <h3 style="margin: 0 0 10px 0;">{summary.get('name', 'Product')}</h3>
            <p><strong>ID:</strong> {summary.get('product_id')}</p>
            <p><strong>Category:</strong> {summary.get('category')}</p>
            <p><strong>Price:</strong> ${summary.get('price')}</p>
            <p><strong>Quality:</strong> {summary.get('quality_grade')}</p>
            <p><strong>Availability:</strong> {'In Stock' if summary.get('availability') else 'Out of Stock'}</p>
        </div>
        '''
        
        return {
            'message': html,
            'type': 'text',
            'is_html': True,
            'diamond_id': summary.get('product_id')
        }

    def _format_assets_response(self, assets: List[Dict], product_id: str) -> Dict[str, Any]:
        """Format media assets (images, videos, certificates) for display"""
        if not assets:
            return {
                'message': f"No media assets available for product {product_id}",
                'type': 'text',
                'is_html': False
            }
        
        return {
            'message': f"Here are the available media assets for product {product_id}:",
            'type': 'media',
            'is_html': False,
            'assets': assets
        }

    def _format_contact_info(self, result: Dict) -> Dict[str, Any]:
        """Format contact location information"""
        if not result.get('success'):
            return {
                'message': "Unable to retrieve contact information at this time.",
                'type': 'text',
                'is_html': False
            }
        
        locations = result.get('locations', [])
        
        html = '''
        <div style="margin: 15px 0;">
            <h3>Our Locations</h3>
        '''
        
        for loc in locations:
            html += f'''
            <div style="margin: 15px 0; padding: 15px; background: #f5f5f5; border-radius: 8px;">
                <h4>{loc.get('name')}</h4>
                <p><strong>Address:</strong> {loc.get('address')}</p>
                <p><strong>Phone:</strong> {loc.get('phone')}</p>
                <p><strong>Email:</strong> {loc.get('email')}</p>
            </div>
            '''
        
        html += '</div>'
        
        return {
            'message': html,
            'type': 'text',
            'is_html': True
        }

    def _generate_conversational_response(
        self,
        user_message: str,
        history: List[Dict]
    ) -> Dict[str, Any]:
        """
        Generate a conversational response using web search when appropriate.
        
        Args:
            user_message: User's query
            history: Conversation history
            
        Returns:
            Response dict
        """
        # Build prompt with context
        prompt = f"""You are a helpful e-commerce assistant for Company X.

KNOWLEDGE BASE:
{COMPANY_KNOWLEDGE_BASE}

CONVERSATION HISTORY:
{self._format_history(history[-3:])}

USER QUERY: {user_message}

Provide a helpful, friendly response. If you don't know the answer from the knowledge base,
use web search to find relevant information. Keep responses concise and actionable."""

        try:
            # Use content model with search enabled
            response = self.content_model.generate_content(prompt)
            
            return {
                'message': response.text,
                'type': 'text',
                'is_html': False
            }
            
        except Exception as e:
            print(f"[Response Generation] Error: {e}")
            return {
                'message': "I apologize, but I'm having trouble generating a response. "
                          "Please try rephrasing your question.",
                'type': 'text',
                'is_html': False
            }

    def _format_history(self, history: List[Dict]) -> str:
        """Format conversation history for prompt inclusion"""
        formatted = []
        for msg in history:
            role = msg.get('role', 'user').upper()
            content = re.sub(r'<[^>]+>', '', msg.get('content', ''))
            formatted.append(f"{role}: {content}")
        return "\n".join(formatted)