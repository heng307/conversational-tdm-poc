"""Main entry point for the actionable RAG agent demo."""

import uvicorn
from threading import Thread
from src.agent.enhanced_rag_agent import EnhancedRagAgent
from src.utils.config_loader import load_config

def start_api_server():
    """Start the FastAPI server in a separate thread."""
    uvicorn.run(
        "src.integrations.account_api:app",
        host="127.0.0.1",
        port=8000,
        log_level="info"
    )

def main():
    try:
        # Start API server in background
        api_thread = Thread(target=start_api_server, daemon=True)
        api_thread.start()
        
        print("\n🤖 Initializing Enhanced RAG Agent...")
        agent = EnhancedRagAgent()
        
        # Initial vector store setup
        print("\n📚 Setting up knowledge base...")
        agent.rebuild_vector_store()
        
        print("\n✨ RAG-powered Banking Assistant")
        print("\nI can help you with:")
        print("- Information about Venture X credit cards")
        print("- Details about 360 checking accounts")
        print("- Create accounts with API integration")
        print("\nExample: 'Create a 360_checking account for John Doe (john@example.com)'")
        print("\nType 'exit' to quit.")
        
        while True:
            try:
                query = input("\nYou: ").strip()
                if not query:
                    continue
                    
                if query.lower() in {"exit", "quit", "bye"}:
                    print("\n👋 Goodbye! Have a great day!")
                    break
                
                # Show thinking indicator
                print("\n🤔 Thinking...")
                result = agent.query(query)
                
                # Format response nicely
                if result["type"] == "validation_error":
                    print(f"\n❌ {result['message']}")
                else:
                    response = result["response"].strip()
                    print("\n🤖 Assistant:", response)
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye! Have a great day!")
                break
            except ConnectionError as e:
                print(f"\n❌ Connection Error: {e}")
                print("\n💡 Tip: Run these commands in another terminal:")
                print("   ollama serve")
                print("   ollama pull llama3")
            except Exception as e:
                print(f"\n❌ Error: {e}")
                print("\n💡 Try rephrasing your question or ask about a different topic.")
                
    except Exception as e:
        print(f"\n❌ Fatal error during initialization: {e}")
        print("\n💡 Please ensure:")
        print("1. You're in the correct directory")
        print("2. Ollama is running (ollama serve)")
        print("3. llama3 model is installed (ollama pull llama3)")
        print("4. All dependencies are installed (pip install -r requirements.txt)")

if __name__ == "__main__":
    main()