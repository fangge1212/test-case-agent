"""RAG Knowledge Store using Chroma vector database.

Manages semantic storage and retrieval of test knowledge from multiple sources:
- Experience markdown files
- User-taught knowledge
- External resources (docs, commits, code)
- Test case patterns
"""

import json
import os
import re
from datetime import datetime
from typing import Optional, List, Dict, Any

import chromadb

try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False


class KnowledgeStore:
    """Manages ChromaDB vector store for test knowledge."""

    def __init__(self, persist_dir: str = "./chroma_db"):
        """Initialize Chroma client and collection.

        Args:
            persist_dir: Directory to persist Chroma database
        """
        os.makedirs(persist_dir, exist_ok=True)
        self.persist_dir = persist_dir
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="test_knowledge",
            metadata={"hnsw:space": "cosine"}
        )

        # Try to use sentence-transformers if available, else use Chroma's default
        self.embedder = None
        if HAS_SENTENCE_TRANSFORMERS:
            try:
                self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e:
                print(f"  Warning: Could not load sentence-transformers ({e}), using Chroma defaults")
                self.embedder = None

    def add_from_markdown(self, file_path: str, metadata: Dict[str, Any]):
        """Chunk markdown file and add to vector store.

        Args:
            file_path: Path to markdown file
            metadata: Base metadata dict (source_file, feature_tags, knowledge_type, etc.)
        """
        if not os.path.isfile(file_path):
            print(f"  Warning: File not found: {file_path}")
            return

        with open(file_path, 'r') as f:
            content = f.read()

        chunks = self._chunk_markdown(content)

        for i, chunk in enumerate(chunks):
            chunk_metadata = {
                **metadata,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "source_file": os.path.basename(file_path)
            }
            self.add_text_chunk(chunk, chunk_metadata)

        print(f"  Added {len(chunks)} chunks from {os.path.basename(file_path)}")

    def add_from_external_resource(self, url: str, content: str,
                                    resource_type: str, metadata: Dict[str, Any]):
        """Add knowledge from external resource (docs, commits, code, etc.).

        Args:
            url: Source URL
            content: Fetched content (text)
            resource_type: 'doc' | 'commit' | 'code' | 'api-ref'
            metadata: Dict with feature_tags, date_added, etc.
        """
        # Choose chunking strategy based on resource type
        if resource_type == "commit":
            chunks = self._chunk_commit(content)
            chunk_size = 400
        elif resource_type == "code":
            chunks = self._chunk_code(content)
            chunk_size = 400
        elif resource_type == "doc" or resource_type == "api-ref":
            chunks = self._chunk_text(content, chunk_size=500)
        else:
            chunks = self._chunk_text(content, chunk_size=500)

        for i, chunk in enumerate(chunks):
            chunk_metadata = {
                **metadata,
                "url": url,
                "resource_type": resource_type,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            self.add_text_chunk(chunk, chunk_metadata)

        print(f"  Added {len(chunks)} chunks from {resource_type}: {url[:60]}")

    def add_text_chunk(self, text: str, metadata: Dict[str, Any]):
        """Add a single text chunk to the vector store.

        Args:
            text: Chunk text content
            metadata: Metadata dict for the chunk
        """
        if not text.strip():
            return

        # Generate embedding if embedder available, else let Chroma handle it
        embedding = None
        if self.embedder:
            emb = self.embedder.encode(text, convert_to_numpy=True)
            embedding = emb.tolist()

        # Generate unique ID from URL or file + content hash
        chunk_id = self._generate_chunk_id(metadata, text)

        # Convert metadata values to strings for Chroma compatibility
        clean_metadata = {}
        for k, v in metadata.items():
            if isinstance(v, list):
                clean_metadata[k] = json.dumps(v)
            elif isinstance(v, (int, float)):
                clean_metadata[k] = str(v)
            else:
                clean_metadata[k] = str(v)

        if embedding:
            self.collection.add(
                ids=[chunk_id],
                documents=[text],
                embeddings=[embedding],
                metadatas=[clean_metadata]
            )
        else:
            # Let Chroma compute embeddings
            self.collection.add(
                ids=[chunk_id],
                documents=[text],
                metadatas=[clean_metadata]
            )

    def retrieve(self, query: str, k: int = 5,
                filter_metadata: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """Semantic search with optional metadata filtering.

        Args:
            query: Search query
            k: Number of top results to return
            filter_metadata: Optional metadata filters

        Returns:
            List of retrieved chunks with metadata
        """
        # Multi-query strategy: original + 2 expanded variants
        queries = [
            query,
            f"how to test {query}",
            f"{query} edge cases and pitfalls"
        ]

        all_results = []
        seen_ids = set()

        for q in queries:
            results = self.collection.query(
                query_texts=[q],
                n_results=k,
                where=filter_metadata if filter_metadata else None
            )

            if results and results["documents"] and results["documents"][0]:
                for idx, (doc, meta, dist) in enumerate(zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                )):
                    chunk_id = results["ids"][0][idx]
                    if chunk_id not in seen_ids:
                        all_results.append({
                            "id": chunk_id,
                            "text": doc,
                            "metadata": meta,
                            "distance": dist
                        })
                        seen_ids.add(chunk_id)

        # Return top k after deduplication
        return all_results[:k]

    def retrieve_for_context(self, feature: str, context: str, k: int = 5) -> str:
        """Context-aware retrieval for specific workflow nodes.

        Args:
            feature: Feature name
            context: Context hint ('research', 'boundary', 'error', 'performance', etc.)
            k: Number of chunks to retrieve

        Returns:
            Formatted string of relevant knowledge chunks
        """
        # Build specialized query based on context
        if context == "boundary":
            base_query = f"boundary testing edge cases parameter limits {feature}"
        elif context == "error":
            base_query = f"error handling failure modes exceptions {feature}"
        elif context == "performance":
            base_query = f"performance optimization throughput scalability {feature}"
        elif context == "integration":
            base_query = f"integration with other features {feature}"
        else:  # general research
            base_query = f"how to test {feature}"

        results = self.retrieve(base_query, k=k)

        if not results:
            return ""

        # Format results into readable string
        lines = []
        for i, result in enumerate(results, 1):
            meta = result["metadata"]
            text = result["text"]

            # Add source context
            source = meta.get("source_file", meta.get("url", "unknown"))
            lines.append(f"\n### Source {i}: {source}")
            if meta.get("section_title"):
                lines.append(f"**Section:** {meta['section_title']}")
            lines.append(f"\n{text}")

        return "---\n".join(lines)

    def _chunk_markdown(self, content: str, chunk_size: int = 300, overlap: int = 20) -> List[str]:
        """Chunk markdown by sections (## headers).

        Args:
            content: Markdown content
            chunk_size: Target tokens per chunk (approximate)
            overlap: Overlap tokens between chunks

        Returns:
            List of text chunks
        """
        # Split by ## headers to preserve sections
        sections = re.split(r'^## ', content, flags=re.MULTILINE)
        chunks = []

        for section in sections:
            if not section.strip():
                continue

            # Further split by paragraph if section is large
            paragraphs = section.split('\n\n')
            current_chunk = []
            current_size = 0

            for para in paragraphs:
                para_tokens = len(para.split())

                if current_size + para_tokens > chunk_size and current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = [para]
                    current_size = para_tokens
                else:
                    current_chunk.append(para)
                    current_size += para_tokens

            if current_chunk:
                chunks.append('\n\n'.join(current_chunk))

        return [c.strip() for c in chunks if c.strip()]

    def _chunk_text(self, content: str, chunk_size: int = 300) -> List[str]:
        """Generic text chunking by sentence/paragraph.

        Args:
            content: Text content
            chunk_size: Target tokens per chunk (approximate)

        Returns:
            List of text chunks
        """
        # Split by paragraph first
        paragraphs = content.split('\n\n')
        chunks = []
        current_chunk = []
        current_size = 0

        for para in paragraphs:
            if not para.strip():
                continue

            para_tokens = len(para.split())

            if current_size + para_tokens > chunk_size and current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_size = para_tokens
            else:
                current_chunk.append(para)
                current_size += para_tokens

        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))

        return [c.strip() for c in chunks if c.strip()]

    def _chunk_commit(self, content: str) -> List[str]:
        """Chunk git commit (message + diff) into logical units.

        Args:
            content: Commit message + diff

        Returns:
            List of text chunks
        """
        # For commits, keep message + key diffs together
        lines = content.split('\n')
        chunks = []
        current = []

        for line in lines:
            current.append(line)
            # Split on file boundaries in diffs
            if line.startswith('diff --git'):
                if len('\n'.join(current)) > 400:  # ~400 tokens
                    chunks.append('\n'.join(current))
                    current = []

        if current:
            chunks.append('\n'.join(current))

        return [c.strip() for c in chunks if c.strip()]

    def _chunk_code(self, content: str) -> List[str]:
        """Chunk source code by function/class definitions.

        Args:
            content: Source code

        Returns:
            List of text chunks
        """
        # Simple heuristic: split by function/class definitions
        lines = content.split('\n')
        chunks = []
        current = []

        for line in lines:
            current.append(line)
            # Split on function/class definitions at start of line
            if (re.match(r'^(def|class|async def)\s+', line) and current and len('\n'.join(current)) > 100):
                # Save previous chunk
                if len(current) > 1:
                    chunks.append('\n'.join(current[:-1]))
                    current = [line]

        if current:
            chunks.append('\n'.join(current))

        return [c.strip() for c in chunks if c.strip()]

    def _generate_chunk_id(self, metadata: Dict[str, Any], text: str) -> str:
        """Generate unique ID for chunk.

        Args:
            metadata: Chunk metadata
            text: Chunk text

        Returns:
            Unique chunk ID
        """
        import hashlib

        # Use source + hash of text for uniqueness
        source = metadata.get("url") or metadata.get("source_file", "unknown")
        text_hash = hashlib.md5(text.encode()).hexdigest()[:8]
        chunk_idx = metadata.get("chunk_index", 0)

        chunk_id = f"{source}_{chunk_idx}_{text_hash}"
        # Sanitize for Chroma (must be alphanumeric, underscore, hyphen)
        chunk_id = re.sub(r'[^a-zA-Z0-9_-]', '_', chunk_id)[:200]

        return chunk_id

    def stats(self) -> Dict[str, Any]:
        """Get knowledge store statistics.

        Returns:
            Dict with collection stats
        """
        count = self.collection.count()

        # Try to get breakdown by source_type
        try:
            results = self.collection.get(limit=10000)
            source_types = {}
            for meta in results["metadatas"]:
                st = meta.get("source_type", "unknown")
                source_types[st] = source_types.get(st, 0) + 1
        except:
            source_types = {}

        return {
            "total_chunks": count,
            "by_source_type": source_types,
            "persist_dir": self.persist_dir
        }

    def clear(self):
        """Clear all data from the collection (for testing/reset)."""
        # Delete and recreate collection
        self.client.delete_collection("test_knowledge")
        self.collection = self.client.get_or_create_collection(
            name="test_knowledge",
            metadata={"hnsw:space": "cosine"}
        )
        print("Cleared knowledge store")


# Singleton instance for convenience
_knowledge_store = None


def get_knowledge_store(persist_dir: str = "./chroma_db") -> KnowledgeStore:
    """Get or create singleton KnowledgeStore instance.

    Args:
        persist_dir: Directory for Chroma persistence

    Returns:
        KnowledgeStore instance
    """
    global _knowledge_store
    if _knowledge_store is None:
        _knowledge_store = KnowledgeStore(persist_dir)
    return _knowledge_store
