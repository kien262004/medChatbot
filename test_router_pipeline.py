"""
Test script cho RouterPipeline
"""
import sys
import os
from dotenv import load_dotenv

# Load .env file
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=env_path)

# Thêm thư mục hiện tại vào path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from query.router_pipeline import RouterPipeline

def test_router_pipeline():
    """Test router pipeline với các câu hỏi mẫu."""
    
    # Khởi tạo pipeline
    print("Đang khởi tạo RouterPipeline...")
    pipeline = RouterPipeline(max_retries=3)
    print("✓ RouterPipeline đã được khởi tạo\n")
    
    # Test cases
    test_queries = [
        # Câu hỏi y tế - nên route đến RAG
        "Paracetamol có tác dụng gì?",
        "Tôi bị đau bụng thì nên dùng thuốc gì?",
        
        # Câu hỏi về kho hàng - nên route đến Database
        "Có bao nhiêu thuốc trong kho?",
        "Thuốc nào đang hết hàng?",
        "Giá bán của Paracetamol là bao nhiêu?",
    ]
    
    print("=" * 80)
    print("TESTING ROUTER PIPELINE")
    print("=" * 80)
    print()
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n[Test {i}/{len(test_queries)}]")
        print(f"Query: {query}")
        print("-" * 80)
        
        try:
            result = pipeline.process_query_unified(query)
            
            print(f"Answer: {result['answer'][:200]}..." if len(result['answer']) > 200 else f"Answer: {result['answer']}")
            print(f"Sources: {result.get('sources', [])}")
            print(f"Confidence: {result.get('confidence', 0.0):.2f}")
            print(f"Is Image: {result.get('is_image', False)}")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
        
        print()
    
    print("=" * 80)
    print("Testing completed!")

if __name__ == "__main__":
    test_router_pipeline()

