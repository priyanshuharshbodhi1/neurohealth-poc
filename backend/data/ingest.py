"""
Fetches health topic data from MedlinePlus and indexes it into Elasticsearch.

MedlinePlus provides a free Health Topics XML export at:
  https://medlineplus.gov/xml.html

We pull the compressed XML, parse it, chunk long articles, generate embeddings
with sentence-transformers, and index everything into our ES medical_knowledge index.
"""

import httpx
import hashlib
import logging
import xml.etree.ElementTree as ET
from search.es_client import index_document, embed_text, setup_index

logger = logging.getLogger(__name__)

MEDLINEPLUS_XML_URL = "https://medlineplus.gov/healthtopics.xml"

# rough token budget — MedlinePlus summaries are usually 200-600 words
MAX_CONTENT_CHARS = 2000


async def run_ingestion() -> None:
    logger.info("Starting MedlinePlus ingestion...")
    await setup_index()

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.get(MEDLINEPLUS_XML_URL)
        resp.raise_for_status()

    topics = _parse_medlineplus_xml(resp.text)
    logger.info("Parsed %d health topics", len(topics))

    indexed = 0
    for topic in topics:
        try:
            embedding = await embed_text(topic["title"] + " " + topic["summary"])
            await index_document(
                doc_id=topic["doc_id"],
                title=topic["title"],
                content=topic["content"],
                summary=topic["summary"],
                url=topic["url"],
                source="MedlinePlus",
                category=topic["category"],
                embedding=embedding,
            )
            indexed += 1
            if indexed % 50 == 0:
                logger.info("Indexed %d topics so far...", indexed)
        except Exception as e:
            logger.warning("Failed to index topic '%s': %s", topic["title"], e)

    logger.info("Ingestion complete. Indexed %d / %d topics.", indexed, len(topics))


def _parse_medlineplus_xml(xml_text: str) -> list[dict]:
    """
    MedlinePlus XML structure (simplified):
    <health-topics>
      <health-topic title="..." url="..." meta-desc="...">
        <full-summary>...</full-summary>
        <group>...</group>
      </health-topic>
    </health-topics>
    """
    topics = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.error("XML parse error: %s", e)
        return []

    for topic_el in root.findall(".//health-topic"):
        title = topic_el.get("title", "").strip()
        url = topic_el.get("url", "")
        meta_desc = topic_el.get("meta-desc", "").strip()

        full_summary_el = topic_el.find("full-summary")
        full_text = ""
        if full_summary_el is not None and full_summary_el.text:
            full_text = full_summary_el.text.strip()

        # strip HTML tags that sometimes appear in the XML
        full_text = _strip_html(full_text)

        group_el = topic_el.find("group")
        category = group_el.text.strip() if group_el is not None and group_el.text else "General"

        if not title:
            continue

        content = full_text[:MAX_CONTENT_CHARS] if full_text else meta_desc
        summary = meta_desc if meta_desc else full_text[:300]

        doc_id = hashlib.md5(url.encode()).hexdigest()[:16]

        topics.append(
            {
                "doc_id": doc_id,
                "title": title,
                "content": content,
                "summary": summary,
                "url": url,
                "category": category,
            }
        )

    return topics


def _strip_html(text: str) -> str:
    import re
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)
    return clean.strip()
