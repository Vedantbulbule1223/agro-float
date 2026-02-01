import re
import calendar
from datetime import datetime, timedelta
from dateutil import parser
import parsedatetime as pdt
import time

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
    PayloadSchemaType,
    Distance,
    VectorParams
)
from qdrant_client.http.exceptions import UnexpectedResponse

# --- Configuration ---
API_KEY = ".."
QDRANT_URL=".."
COLLECTION_NAME = "argo_summaries"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
VECTOR_SIZE = 384

# --- Clients & models ---
client = QdrantClient(url=QDRANT_URL, api_key=API_KEY)
encoder = SentenceTransformer(EMBEDDING_MODEL)

def ensure_date_keyword_index(client: QdrantClient, collection_name: str, vector_size: int):
    print(f"Checking for collection and 'date' index...")

    try:
        coll_info = client.get_collection(collection_name)
        # if payload_schema already has date as keyword, done
        if "date" in coll_info.payload_schema:
            if coll_info.payload_schema["date"].data_type == "keyword":
                print("✅ 'date' is already indexed as keyword.")
                return
            else:
                print("⚠️ 'date' exists but not keyword type; cannot reindex automatically.")
                return
    except UnexpectedResponse:
        print(f"Collection '{collection_name}' not found — creating it.")
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )
        print("✅ Collection created.")

    # Create the payload index for 'date' field
    try:
        client.create_payload_index(
            collection_name=collection_name,
            field_name="date",
            field_schema=PayloadSchemaType.KEYWORD
        )
        print("🎉 Created keyword index on 'date'.")
        time.sleep(1)
    except Exception as e:
        print(f"⚠️ Failed to create payload index for 'date'. Error: {e}")

    # Print schema to verify
    new_info = client.get_collection(collection_name)
    print("Payload schema now:", new_info.payload_schema)


def extract_date(query: str):
    match = re.search(r'(\d+)(st|nd|rd|th)\s+(\w+day)\s+of\s+(\w+)\s+(\d{4})',
                      query, re.IGNORECASE)
    if match:
        nth, _, weekday_name, month_name, year = match.groups()
        try:
            weekday_num = list(calendar.day_name).index(weekday_name.capitalize())
            month_num = list(calendar.month_name).index(month_name.capitalize())
        except ValueError:
            return None

        c = calendar.Calendar()
        count = 0
        for day in c.itermonthdates(int(year), month_num):
            if day.month == month_num and day.weekday() == weekday_num:
                count += 1
                if count == int(nth):
                    return day

    cal = pdt.Calendar()
    time_struct, parse_status = cal.parse(query, datetime.now())
    if parse_status > 0:
        return datetime(*time_struct[:6]).date()

    try:
        return parser.parse(query, fuzzy=True).date()
    except Exception:
        return None


def extract_date_range(query: str):
    range_match = re.search(
        r'(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})\s+to\s+(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})',
        query, re.IGNORECASE
    )
    if range_match:
        start = extract_date(range_match.group(1))
        end = extract_date(range_match.group(2))
        if start and end:
            days = (end - start).days + 1
            return [start + timedelta(days=i) for i in range(days)]
    single = extract_date(query)
    return [single] if single else []


def search(query: str, top_k: int = 20):
    dates = extract_date_range(query)
    query_filter = None

    if dates and dates[0]:
        ds = dates[0].isoformat()
        query_filter = Filter(
            must=[
                FieldCondition(key="date", match=MatchValue(value=ds))
            ]
        )
        print("Filtering for date:", ds)
    else:
        print("No date filter.")

    vec = encoder.encode(query).tolist()
    results = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=vec,
        query_filter=query_filter,
        limit=top_k,
        with_payload=True
    )
    return results


if __name__ == "__main__":
    ensure_date_keyword_index(client, COLLECTION_NAME, VECTOR_SIZE)
    print("-" * 40)
    for q in [
        "temperature from 2nd january to 4th january 2025",
        "some random query 30th july 2025"
    ]:
        print("Query:", q)
        try:
            res = search(q)
            print("Count:", len(res))
            if res:
                print("Sample payload:", res[0].payload)
        except Exception as ex:
            print("❌ Error during search:", ex)
        print("-" * 40)
