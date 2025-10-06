"""Main entry point for the API version of the RAG agent."""

from flask import Flask, request, jsonify
from src.agent.enhanced_rag_agent import EnhancedRagAgent

def create_app():
    app = Flask(__name__)
    
    # Initialize agent immediately
    print("\n🤖 Initializing Enhanced RAG Agent...")
    agent = EnhancedRagAgent()
    print("\n📚 Setting up knowledge base...")
    agent.rebuild_vector_store()

    @app.route('/chat', methods=['POST'])
    def chat():
        """Handle chat messages."""
        try:
            data = request.get_json()
            if not data or 'message' not in data:
                return jsonify({
                    'error': 'Missing message in request body'
                }), 400
                
            query = data['message'].strip()
            if not query:
                return jsonify({
                    'error': 'Empty message'
                }), 400
                
            result = agent.query(query)
            return jsonify(result)
            
        except Exception as e:
            return jsonify({
                'error': str(e)
            }), 500

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=8000, use_reloader=False)