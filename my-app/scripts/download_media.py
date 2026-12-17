import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse, unquote
import requests

SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_FILE = SCRIPT_DIR / "outputt.json"
OUTPUT_JSON = SCRIPT_DIR / "questions_clean.json"
MEDIA_DIR = SCRIPT_DIR.parent / "public" / "media"

MEDIA_DIR.mkdir(parents=True, exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BezNehod-StudentProject/1.0"
})

def build_cdx_index() -> dict[str, tuple[str, str, str]]:
    """Stáhne seznam všech dostupných snímků etesty2.mdcr.cz z Wayback CDX API."""
    print("Načítám index dostupných souborů z Wayback Machine (CDX API)...")
    cdx_url = (
        "https://web.archive.org/cdx/search/cdx"
        "?url=etesty2.mdcr.cz/*"
        "&output=json"
        "&filter=statuscode:200"
        "&fl=timestamp,original,mimetype"
    )
    resp = session.get(cdx_url, timeout=60)
    resp.raise_for_status()
    rows = resp.json()

    index: dict[str, tuple[str, str, str]] = {}
    # Přeskočíme hlavičku ["timestamp", "original", "mimetype"]
    for timestamp, original, mimetype in rows[1:]:
        parsed = urlparse(original)
        # Normalizace cesty (malá písmena + dekódování %20 pro spolehlivé párování)
        norm_path = unquote(parsed.path).lower()
        # Uložíme vždy nejnovější dostupný snímek (řádky jdou chronologicky)
        index[norm_path] = (timestamp, original, mimetype.lower())

    print(f"Index načten: nalezeno {len(index)} unikátních archivovaných souborů.")
    return index

def download_task(
    safe_id: str,
    idx: int,
    rel_link: str,
    cdx_match: tuple[str, str, str] | None
) -> tuple[str, int, str | None, str | None]:
    # 1. Resume kontrola: pokud už je na disku, nestahujeme
    existing = list(MEDIA_DIR.glob(f"{safe_id}_{idx}.*"))
    if existing:
        return safe_id, idx, f"/media/{existing[0].name}", None

    if not cdx_match:
        return safe_id, idx, None, f"Nenalezeno v CDX archivu ({rel_link})"

    timestamp, original_url, mimetype = cdx_match
    wayback_url = f"https://web.archive.org/web/{timestamp}if_/{original_url}"

    time.sleep(0.35)  # Ochrana proti rate-limitu Wayback Machine

    try:
        resp = session.get(wayback_url, timeout=30)
        resp.raise_for_status()

        ct = resp.headers.get("Content-Type", mimetype).lower()
        if "text/html" in ct:
            return safe_id, idx, None, "Wayback vrátil HTML místo média"

        ext = Path(urlparse(original_url).path).suffix
        if not ext:
            if "mp4" in ct or "video" in ct:
                ext = ".mp4"
            elif "png" in ct:
                ext = ".png"
            elif "gif" in ct:
                ext = ".gif"
            else:
                ext = ".jpg"

        filename = f"{safe_id}_{idx}{ext}"
        (MEDIA_DIR / filename).write_bytes(resp.content)
        return safe_id, idx, f"/media/{filename}", None

    except Exception as e:
        return safe_id, idx, None, str(e)

def main():
    cdx_index = build_cdx_index()

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    cleaned_data = {}
    tasks = []

    for q_id, q_data in raw_data.items():
        safe_id = q_id.strip() if q_id.strip() else f"missing_{q_data['answers'][0]['id']}"
        cleaned_data[safe_id] = q_data
        for idx, res in enumerate(q_data.get("resources", [])):
            rel_link = res.get("imageLink") or res.get("videoLink")
            if not rel_link:
                continue
            norm_key = unquote(rel_link).lower()
            cdx_match = cdx_index.get(norm_key)
            tasks.append((safe_id, idx, rel_link, cdx_match))

    print(f"Spouštím stahování {len(tasks)} medií...")

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(download_task, q_id, idx, rel_link, match)
            for q_id, idx, rel_link, match in tasks
        ]
        done_count = 0
        err_count = 0

        for future in as_completed(futures):
            safe_id, idx, local_path, err = future.result()
            done_count += 1
            if local_path:
                cleaned_data[safe_id]["resources"][idx]["localPath"] = local_path
                if done_count % 25 == 0:
                    print(f"[PROGRES] {done_count}/{len(tasks)} (poslední: {local_path})")
            elif err:
                err_count += 1
                print(f"[ERR] {safe_id}_{idx}: {err}")

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

    print(f"\nHotovo! Úspěšně staženo: {done_count - err_count}, Chybí: {err_count}")
    print(f"Čistý JSON uložen do: {OUTPUT_JSON}")

if __name__ == "__main__":
    main()