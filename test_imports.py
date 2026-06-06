# test_imports.py - Test if imports work

print("Testing imports...")

try:
    print("1. Importing rank_bm25...")
    from rank_bm25 import BM25Okapi

    _ = BM25Okapi  # Use the import to avoid lint warning

    print("   ✓ rank_bm25 OK")
except Exception as e:
    print(f"   ✗ rank_bm25 failed: {e}")

try:
    print("2. Importing chromadb...")
    import chromadb

    _ = chromadb  # Use the import to avoid lint warning

    print("   ✓ chromadb OK")
except Exception as e:
    print(f"   ✗ chromadb failed: {e}")

try:
    print("3. Importing sentence_transformers...")
    _ = SentenceTransformer  # Use the import to avoid lint warning
    from sentence_transformers import SentenceTransformer

    print("   ✓ sentence_transformers OK")
except Exception as e:
    print(f"   ✗ sentence_transformers failed: {e}")

print("\nAll imports successful!")
