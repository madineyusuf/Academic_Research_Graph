from __future__ import annotations

import csv
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://api.openalex.org"
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
UNIVERSITIES_FILE = ROOT / "universities.json"
OUTPUT_JSON = DATA_DIR / "academics.json"
OUTPUT_CSV = DATA_DIR / "academics.csv"
AUDIT_JSON = DATA_DIR / "collection_audit.json"
CHECKPOINT = DATA_DIR / "checkpoint.json"

API_KEY = os.getenv("OPENALEX_API_KEY", "").strip()

# Küçük sayfa boyutu yanıtın indirilmesini kolaylaştırır.
PER_PAGE = 50

# Her üniversitede en fazla 20 sayfa (500 yazar profili) taranır.
# Daha fazlasını istersen MAX_PAGES_PER_UNIVERSITY değerini artırabilirsin.
MAX_PAGES_PER_UNIVERSITY = 20

CONNECT_TIMEOUT = 15
READ_TIMEOUT = 120
REQUEST_DELAY_SECONDS = 0.3

def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())

def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)

def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=2,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=5, pool_maxsize=5)
    session.mount("https://", adapter)
    session.headers.update({
        "User-Agent": "AcademicExpertiseStudentProject/1.1 (OpenAlex API)"
    })
    return session

class OpenAlexClient:
    def __init__(self) -> None:
        self.session = make_session()

    def get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        query = dict(params)
        if API_KEY:
            query["api_key"] = API_KEY
        response = self.session.get(
            f"{BASE_URL}/{endpoint.lstrip('/')}",
            params=query,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
        )
        if not response.ok:
            detail = response.text[:2000]
            raise requests.HTTPError(
                f"{response.status_code} {response.reason} for {response.url}\n"
                f"OpenAlex response: {detail}",
                response=response,
            )
        return response.json()

    def find_institution(self, university: dict[str, str]) -> dict[str, Any] | None:
        payload = self.get("institutions", {
            "search": university["name"],
            "per_page": 25,
            "select": "id,display_name,country_code",
        })
        wanted = norm(university["name"])
        code = university["country_code"].upper()
        exact = [
            item for item in payload.get("results", [])
            if norm(item.get("display_name", "")) == wanted
            and (item.get("country_code") or "").upper() == code
        ]
        return exact[0] if len(exact) == 1 else None

    def iter_authors(self, institution_id: str):
        cursor = "*"
        page = 0
        while cursor and page < MAX_PAGES_PER_UNIVERSITY:
            page += 1
            params = {
                "filter": f"last_known_institutions.id:{institution_id}",
                "per_page": PER_PAGE,
                "cursor": cursor,
            }
            payload = self.get("authors", params)
            results = payload.get("results", [])
            meta = payload.get("meta") or {}
            print(
                f"    Sayfa {page}: {len(results)} kayıt "
                f"(toplam eşleşme yaklaşık: {meta.get('count', '?')})",
                flush=True,
            )
            yield results
            cursor = meta.get("next_cursor")
            if not results:
                break
            time.sleep(REQUEST_DELAY_SECONDS)

def get_cs_fields(author: dict[str, Any]) -> list[str]:
    fields = []
    seen = set()
    for topic in author.get("topics") or []:
        field_name = norm((topic.get("field") or {}).get("display_name", ""))
        if field_name != "computer science":
            continue
        topic_name = str(topic.get("display_name") or "").strip()
        key = norm(topic_name)
        if topic_name and key and key not in seen:
            seen.add(key)
            fields.append(topic_name)
    return fields

def load_checkpoint() -> dict[str, Any]:
    if CHECKPOINT.exists():
        try:
            return json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("Checkpoint okunamadı; yeni toplama başlatılıyor.")
    return {"completed_universities": [], "records": [], "audit": []}

def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not UNIVERSITIES_FILE.exists():
        raise FileNotFoundError("universities.json bulunamadı.")

    universities = json.loads(UNIVERSITIES_FILE.read_text(encoding="utf-8"))
    client = OpenAlexClient()
    checkpoint = load_checkpoint()

    records = checkpoint.get("records", [])
    audit = checkpoint.get("audit", [])
    completed = set(checkpoint.get("completed_universities", []))
    seen = {
        (norm(r.get("name", "")), norm(r.get("institution", "")))
        for r in records
    }

    try:
        for index, university in enumerate(universities, start=1):
            uni_name = university["name"]
            if uni_name in completed:
                print(f"[{index}/30] {uni_name} - zaten tamamlandı, atlanıyor.")
                continue

            print(f"[{index}/30] {uni_name}", flush=True)
            institution = client.find_institution(university)
            if not institution:
                audit.append({
                    "university": uni_name,
                    "status": "institution_not_uniquely_matched",
                })
                completed.add(uni_name)
                save_json(CHECKPOINT, {
                    "completed_universities": sorted(completed),
                    "records": records,
                    "audit": audit,
                })
                continue

            inst_id = institution["id"].rsplit("/", 1)[-1]
            scanned = 0
            added = 0
            pages = 0

            for page_records in client.iter_authors(inst_id):
                pages += 1
                scanned += len(page_records)
                for author in page_records:
                    fields = get_cs_fields(author)
                    if not fields:
                        continue

                    name = str(author.get("display_name") or "").strip()
                    if not name:
                        continue
                    key = (norm(name), norm(uni_name))
                    if key in seen:
                        continue
                    seen.add(key)

                    records.append({
                        "name": name,
                        "title": None,
                        "country": university["country"],
                        "institution": uni_name,
                        "department": "Computer Engineering-Computer Science",
                        "fields": fields,
                    })
                    added += 1

                # Her sayfadan sonra checkpoint: kesilirse baştan başlamaz.
                save_json(CHECKPOINT, {
                    "completed_universities": sorted(completed),
                    "records": records,
                    "audit": audit,
                    "current_university": uni_name,
                    "current_page": pages,
                })

            audit.append({
                "university": uni_name,
                "openalex_institution_id": inst_id,
                "openalex_institution_name": institution.get("display_name"),
                "authors_scanned": scanned,
                "cs_topic_authors_collected": added,
                "pages_scanned": pages,
                "page_limit": MAX_PAGES_PER_UNIVERSITY,
                "status": "completed",
            })
            completed.add(uni_name)
            save_json(CHECKPOINT, {
                "completed_universities": sorted(completed),
                "records": records,
                "audit": audit,
            })
            print(f"    Bu üniversiteden eklenen CS araştırmacısı: {added}", flush=True)

    except KeyboardInterrupt:
        print("\nİşlem durduruldu. İlerleme checkpoint.json dosyasına kaydedildi.")
        print("Tekrar python collect_openalex.py çalıştırırsan tamamlanan üniversiteler atlanır.")
    except requests.RequestException as exc:
        print(f"\nAğ/API hatası: {exc}")
        print("O ana kadarki ilerleme checkpoint.json dosyasında saklandı.")

    # Her durumda o ana kadar toplanan verileri dışa aktar.
    save_json(OUTPUT_JSON, records)
    save_json(AUDIT_JSON, audit)

    with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as file:
        columns = ["name", "title", "country", "institution", "department", "fields"]
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["fields"] = "; ".join(record.get("fields", []))
            writer.writerow(row)

    print("\nMevcut sonuçlar kaydedildi.")
    print(f"Tamamlanan üniversite: {len(completed)}/{len(universities)}")
    print(f"Şu ana kadar toplanan akademisyen: {len(records)}")
    print("Dosyalar: data/academics.json, data/academics.csv, data/collection_audit.json")
    print("Devam bilgisi: data/checkpoint.json")

if __name__ == "__main__":
    main()