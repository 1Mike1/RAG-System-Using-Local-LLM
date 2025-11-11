#!/usr/bin/env python3
"""
Example usage script for PDF QA API
Demonstrates how to interact with the API programmatically
"""
import requests
import json
import sys
from pathlib import Path

# API Configuration
API_BASE_URL = "http://localhost:8000/api/v1"


def check_health():
    """Check API health status."""
    print("🏥 Checking API health...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        response.raise_for_status()
        health_data = response.json()
        
        print(f"✅ Status: {health_data['status']}")
        print(f"📊 Ollama Available: {health_data['ollama_available']}")
        print(f"💾 Vector DB Available: {health_data['vector_db_available']}")
        print(f"📌 Version: {health_data['version']}")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False


def upload_pdf(file_path):
    """Upload a PDF file to the API."""
    print(f"\n📤 Uploading PDF: {file_path}")
    
    if not Path(file_path).exists():
        print(f"❌ File not found: {file_path}")
        return None
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/pdf')}
            response = requests.post(f"{API_BASE_URL}/upload", files=files)
            response.raise_for_status()
            
        data = response.json()
        print(f"✅ Upload successful!")
        print(f"   Document ID: {data['document_id']}")
        print(f"   Filename: {data['filename']}")
        print(f"   Chunks: {data['chunks_count']}")
        return data['document_id']
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        return None


def query_document(question, document_id=None, top_k=3):
    """Query the uploaded documents."""
    print(f"\n❓ Querying: {question}")
    
    payload = {
        "question": question,
        "top_k": top_k
    }
    
    if document_id:
        payload["document_id"] = document_id
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        data = response.json()
        
        print(f"\n💡 Answer:")
        print(f"{data['answer']}")
        
        print(f"\n📝 Context ({len(data['context'])} chunks):")
        for i, context in enumerate(data['context'], 1):
            preview = context[:150] + "..." if len(context) > 150 else context
            print(f"{i}. {preview}")
        
        if data.get('document_ids'):
            print(f"\n📄 Source Documents: {', '.join(data['document_ids'])}")
        
        return data
    except Exception as e:
        print(f"❌ Query failed: {e}")
        return None


def interactive_mode():
    """Run in interactive query mode."""
    print("\n🤖 Interactive Query Mode")
    print("Type 'quit' or 'exit' to stop\n")
    
    while True:
        question = input("Your question: ").strip()
        
        if question.lower() in ['quit', 'exit', 'q']:
            print("👋 Goodbye!")
            break
        
        if not question:
            continue
        
        query_document(question)
        print("\n" + "-" * 50 + "\n")


def main():
    """Main function."""
    print("=" * 60)
    print("📚 PDF QA API - Example Usage")
    print("=" * 60)
    
    # Check health
    if not check_health():
        print("\n⚠️ API is not healthy. Please check the service.")
        sys.exit(1)
    
    # Example: Upload a PDF
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
        document_id = upload_pdf(pdf_path)
        
        if document_id:
            # Example queries
            print("\n" + "=" * 60)
            print("Running example queries...")
            print("=" * 60)
            
            query_document("What is the main topic of the document?")
            query_document("Summarize the key points in the document")
            query_document("What are the important conclusions?")
            
            # Interactive mode
            response = input("\n🎮 Enter interactive mode? (y/n): ").strip().lower()
            if response == 'y':
                interactive_mode()
    else:
        print("\n📖 Usage:")
        print(f"  python {sys.argv[0]} <path_to_pdf>")
        print("\nOr query existing documents:")
        
        response = input("🎮 Enter interactive mode? (y/n): ").strip().lower()
        if response == 'y':
            interactive_mode()


if __name__ == "__main__":
    main()
