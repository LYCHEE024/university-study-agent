"""
Vector Service - Handles embeddings and semantic search using ChromaDB
"""
# Patch sqlite3 with pysqlite3-binary so chromadb works on older Linux systems
try:
    __import__('pysqlite3')
    import sys
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
import logging
import os
from sentence_transformers import SentenceTransformer

# Configure HuggingFace to use Chinese mirror and skip online validation
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['TRANSFORMERS_OFFLINE'] = '1'  # Force offline mode - use cached models only
os.environ['HF_HUB_OFFLINE'] = '1'  # Disable HuggingFace Hub connectivity checks

logger = logging.getLogger(__name__)


class VectorService:
    """Service for managing embeddings and vector search"""

    def __init__(self, persist_directory: str = "./vector-db/chroma", collection_name: str = "study_agent_embeddings"):
        """
        Initialize vector service with ChromaDB

        Args:
            persist_directory: Directory to persist ChromaDB data
            collection_name: Name of the collection to use
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name

        # Create directory if it doesn't exist
        os.makedirs(persist_directory, exist_ok=True)

        # Initialize ChromaDB client (disable telemetry to avoid posthog capture() bug)
        logger.info(f"Initializing ChromaDB at {persist_directory}")
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "University Study Agent slide embeddings"}
        )

        # Initialize embedding model from local cache
        # Using all-MiniLM-L6-v2 which is small, fast, and well-supported
        logger.info("Loading embedding model from local cache")
        logger.info("Model: sentence-transformers/all-MiniLM-L6-v2")

        try:
            # Load from HuggingFace cache snapshot directory
            model_snapshot_path = os.path.expanduser(
                '~/.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf'
            )

            if os.path.exists(model_snapshot_path):
                # Load from snapshot - no internet check needed
                self.embedding_model = SentenceTransformer(model_snapshot_path, device='cpu')
                logger.info("✅ Embedding model loaded successfully from local cache")
            else:
                # Fallback: try default cache location
                logger.warning(f"Snapshot path not found: {model_snapshot_path}")
                logger.info("Trying default cache location...")
                self.embedding_model = SentenceTransformer(
                    'sentence-transformers/all-MiniLM-L6-v2',
                    device='cpu'
                )
                logger.info("✅ Embedding model loaded from default cache")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            logger.error("Please ensure the model is cached locally")
            raise

        logger.info(f"Vector service initialized. Collection: {collection_name}")

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text using local model

        Args:
            text: Text to embed

        Returns:
            List of floats representing the embedding
        """
        embedding = self.embedding_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts using local model

        Args:
            texts: List of texts to embed

        Returns:
            List of embeddings
        """
        # Process in batches for better performance
        batch_size = 32
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            embeddings = self.embedding_model.encode(batch, convert_to_numpy=True, show_progress_bar=False)
            all_embeddings.extend([emb.tolist() for emb in embeddings])
            logger.info(f"Generated embeddings for batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")

        return all_embeddings

    def add_slide(
        self,
        slide_id: str,
        text: str,
        metadata: Dict,
        embedding: Optional[List[float]] = None
    ):
        """
        Add a slide to the vector database

        Args:
            slide_id: Unique identifier for the slide
            text: Text content from the slide
            metadata: Metadata (week_id, slide_number, title, etc.)
            embedding: Pre-computed embedding (optional, will generate if not provided)
        """
        if embedding is None:
            embedding = self.generate_embedding(text)

        self.collection.add(
            ids=[slide_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata]
        )

        logger.debug(f"Added slide {slide_id} to vector database")

    def add_slides_batch(
        self,
        slide_ids: List[str],
        texts: List[str],
        metadatas: List[Dict],
        embeddings: Optional[List[List[float]]] = None
    ):
        """
        Add multiple slides to the vector database

        Args:
            slide_ids: List of unique identifiers
            texts: List of text contents
            metadatas: List of metadata dicts
            embeddings: Pre-computed embeddings (optional)
        """
        if not slide_ids:
            logger.warning("No slides to add")
            return

        if embeddings is None:
            logger.info(f"Generating embeddings for {len(texts)} slides...")
            embeddings = self.generate_embeddings_batch(texts)

        self.collection.add(
            ids=slide_ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        logger.info(f"Added {len(slide_ids)} slides to vector database")

    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Semantic search for similar slides

        Args:
            query: Search query text
            n_results: Number of results to return
            filter_metadata: Optional metadata filter (e.g., {"week_id": "123"})

        Returns:
            Dict with ids, documents, metadatas, and distances
        """
        # Generate query embedding
        query_embedding = self.generate_embedding(query)

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=filter_metadata if filter_metadata else None
        )

        return {
            "ids": results["ids"][0] if results["ids"] else [],
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
            "distances": results["distances"][0] if results["distances"] else []
        }

    def search_by_embedding(
        self,
        embedding: List[float],
        n_results: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Search using a pre-computed embedding

        Args:
            embedding: Query embedding
            n_results: Number of results to return
            filter_metadata: Optional metadata filter

        Returns:
            Dict with ids, documents, metadatas, and distances
        """
        results = self.collection.query(
            query_embeddings=[embedding],
            n_results=n_results,
            where=filter_metadata if filter_metadata else None
        )

        return {
            "ids": results["ids"][0] if results["ids"] else [],
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
            "distances": results["distances"][0] if results["distances"] else []
        }

    def get_slide(self, slide_id: str) -> Optional[Dict]:
        """
        Retrieve a specific slide by ID

        Args:
            slide_id: Slide identifier

        Returns:
            Dict with slide data or None if not found
        """
        try:
            result = self.collection.get(ids=[slide_id])

            if result["ids"]:
                return {
                    "id": result["ids"][0],
                    "document": result["documents"][0],
                    "metadata": result["metadatas"][0]
                }
            return None

        except Exception as e:
            logger.error(f"Error retrieving slide {slide_id}: {str(e)}")
            return None

    def delete_slide(self, slide_id: str):
        """
        Delete a slide from the vector database

        Args:
            slide_id: Slide identifier
        """
        self.collection.delete(ids=[slide_id])
        logger.info(f"Deleted slide {slide_id} from vector database")

    def delete_slides_batch(self, slide_ids: List[str]):
        """
        Delete multiple slides

        Args:
            slide_ids: List of slide identifiers
        """
        if not slide_ids:
            return

        self.collection.delete(ids=slide_ids)
        logger.info(f"Deleted {len(slide_ids)} slides from vector database")

    def delete_by_metadata(self, filter_metadata: Dict):
        """
        Delete slides matching metadata filter

        Args:
            filter_metadata: Metadata filter (e.g., {"week_id": "123"})
        """
        # Get matching slides
        results = self.collection.get(where=filter_metadata)

        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            logger.info(f"Deleted {len(results['ids'])} slides matching filter")

    def get_collection_stats(self) -> Dict:
        """
        Get statistics about the collection

        Returns:
            Dict with collection stats
        """
        count = self.collection.count()

        return {
            "collection_name": self.collection_name,
            "total_slides": count,
            "persist_directory": self.persist_directory
        }

    def find_similar_slides(
        self,
        slide_id: str,
        n_results: int = 5,
        exclude_self: bool = True
    ) -> Dict:
        """
        Find slides similar to a given slide

        Args:
            slide_id: Reference slide ID
            n_results: Number of similar slides to return
            exclude_self: Whether to exclude the reference slide from results

        Returns:
            Dict with similar slides
        """
        # Get the reference slide
        slide = self.get_slide(slide_id)

        if not slide:
            return {"ids": [], "documents": [], "metadatas": [], "distances": []}

        # Get its embedding by searching with its document
        query_embedding = self.generate_embedding(slide["document"])

        # Search for similar
        n_results_adjusted = n_results + 1 if exclude_self else n_results

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results_adjusted
        )

        # Process results
        ids = results["ids"][0] if results["ids"] else []
        documents = results["documents"][0] if results["documents"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []
        distances = results["distances"][0] if results["distances"] else []

        # Exclude self if requested
        if exclude_self and ids and ids[0] == slide_id:
            ids = ids[1:]
            documents = documents[1:]
            metadatas = metadatas[1:]
            distances = distances[1:]

        return {
            "ids": ids[:n_results],
            "documents": documents[:n_results],
            "metadatas": metadatas[:n_results],
            "distances": distances[:n_results]
        }

    def get_slides_by_week(self, week_id: str) -> List[Dict]:
        """
        Get all slides for a specific week

        Args:
            week_id: Week identifier

        Returns:
            List of slide dicts
        """
        results = self.collection.get(where={"week_id": week_id})

        if not results["ids"]:
            return []

        slides = []
        for i in range(len(results["ids"])):
            slides.append({
                "id": results["ids"][i],
                "document": results["documents"][i],
                "metadata": results["metadatas"][i]
            })

        return slides

    def reset_collection(self):
        """
        Delete and recreate the collection (DANGEROUS!)
        """
        logger.warning(f"Resetting collection: {self.collection_name}")

        # Delete the collection
        self.client.delete_collection(self.collection_name)

        # Recreate it
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "University Study Agent slide embeddings"}
        )

        logger.info("Collection reset complete")
