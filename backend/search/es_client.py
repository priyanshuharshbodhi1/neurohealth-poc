from elasticsearch import AsyncElasticsearch
from sentence_transformers import SentenceTransformer
from config import get_settings
from models import RetrievedDocument
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# module-level singletons — loaded once at startup
_es: AsyncElasticsearch | None = None
_embedder: SentenceTransformer | None = None


def get_es() -> AsyncElasticsearch:
    global _es
    if _es is None:
        _es = AsyncElasticsearch(hosts=[settings.elasticsearch_url])
    return _es


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        logger.info("Loading embedding model %s", settings.embedding_model)
        _embedder = SentenceTransformer(settings.embedding_model)
    return _embedder


async def embed_text(text: str) -> list[float]:
    embedder = get_embedder()
    vector = embedder.encode(text, normalize_embeddings=True)
    return vector.tolist()


INDEX_MAPPINGS = {
    "mappings": {
        "properties": {
            "title": {"type": "text", "analyzer": "english"},
            "content": {"type": "text", "analyzer": "english"},
            "summary": {"type": "text", "analyzer": "english"},
            "url": {"type": "keyword"},
            "source": {"type": "keyword"},
            "category": {"type": "keyword"},
            "embedding": {
                "type": "dense_vector",
                "dims": settings.elasticsearch_embedding_dim,
                "index": True,
                "similarity": "cosine",
            },
        }
    },
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
    },
}


async def setup_index() -> None:
    es = get_es()
    exists = await es.indices.exists(index=settings.elasticsearch_index)
    if not exists:
        await es.indices.create(index=settings.elasticsearch_index, body=INDEX_MAPPINGS)
        logger.info("Created index %s", settings.elasticsearch_index)
    else:
        logger.info("Index %s already exists", settings.elasticsearch_index)


async def index_document(
    doc_id: str,
    title: str,
    content: str,
    summary: str,
    url: str,
    source: str,
    category: str,
    embedding: list[float],
) -> None:
    es = get_es()
    await es.index(
        index=settings.elasticsearch_index,
        id=doc_id,
        document={
            "title": title,
            "content": content,
            "summary": summary,
            "url": url,
            "source": source,
            "category": category,
            "embedding": embedding,
        },
    )


async def hybrid_search(
    query_text: str,
    query_embedding: list[float],
    k: int = 5,
) -> list[RetrievedDocument]:
    """
    Combines BM25 full-text search with kNN dense-vector search using
    Elasticsearch's Reciprocal Rank Fusion (RRF). RRF is more stable than
    manual score combination because it works on rank positions rather than
    raw scores, so BM25 and cosine scores don't need to be on the same scale.
    """
    es = get_es()

    response = await es.search(
        index=settings.elasticsearch_index,
        size=k,
        query={
            "bool": {
                "should": [
                    {
                        "multi_match": {
                            "query": query_text,
                            "fields": ["title^2.5", "summary^1.5", "content"],
                            "type": "best_fields",
                        }
                    }
                ]
            }
        },
        knn={
            "field": "embedding",
            "query_vector": query_embedding,
            "k": k,
            "num_candidates": settings.retrieval_candidates,
        },
        rank={"rrf": {"window_size": settings.retrieval_candidates}},
    )

    results = []
    for hit in response["hits"]["hits"]:
        src = hit["_source"]
        results.append(
            RetrievedDocument(
                doc_id=hit["_id"],
                title=src["title"],
                content=src["content"][:800],  # truncate for prompt budget
                url=src.get("url", ""),
                source=src.get("source", "MedlinePlus"),
                rrf_score=hit.get("_score", 0.0),
            )
        )

    return results


async def health_check() -> bool:
    try:
        es = get_es()
        info = await es.cluster.health()
        return info["status"] in ("green", "yellow")
    except Exception:
        return False
