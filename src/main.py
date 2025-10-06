"""Main entry point for the RAG agent demo."""

from src.agent.enhanced_rag_agent import EnhancedRagAgent

def main():
    try:
        print("\n🤖 Initializing Enhanced RAG Agent...")
        agent = EnhancedRagAgent()
        
        # Initial vector store setup
        print("\n📚 Setting up knowledge base...")
        agent.rebuild_vector_store()
        
        print("\n✨ RAG-powered Banking Assistant")
        print("\nI can help you with:")
        print("- Information about Venture X credit cards")
        print("- Details about 360 checking accounts")
        print("- Account creation process")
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